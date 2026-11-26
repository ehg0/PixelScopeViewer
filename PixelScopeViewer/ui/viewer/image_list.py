"""ImageViewer の画像一覧の管理（読み込み・切り替え・閉じる・画像 menu・差分画像）。"""

import contextlib
from collections.abc import Iterable
from pathlib import Path

import numpy as np
from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QPixmap
from PySide6.QtWidgets import QDialog, QFileDialog, QMessageBox, QWidgetAction

from PixelScopeViewer.core.constants import STANDARD_IMAGE_EXTENSIONS
from PixelScopeViewer.core.image_io import ImageLoaderRegistry, load_image
from PixelScopeViewer.ui.common.qt_image import numpy_to_qimage
from PixelScopeViewer.ui.diff import DiffDialog
from PixelScopeViewer.ui.viewer.widgets.image_nav import ImageListPopup, relayout_menubar


class ImageListManager:
    """viewer.images（読み込んだ画像の dict のリスト）への追加・削除と、表示する画像の切り替えを行う。

    各画像の dict には、閉じても他の画像で再利用しない id を持たせる。
    """

    def __init__(self, viewer):
        self.viewer = viewer
        self._next_id = 0

    def _new_id(self) -> int:
        image_id = self._next_id
        self._next_id += 1
        return image_id

    def index_of(self, image_id: int | None) -> int | None:
        """id の画像の viewer.images での index を返す。見つからない場合や id が None の場合は None。"""
        if image_id is None:
            return None
        return next((i for i, img in enumerate(self.viewer.images) if img["id"] == image_id), None)

    def find(self, image_id: int | None) -> dict | None:
        """id の画像の dict を返す。見つからない場合や id が None の場合は None。"""
        idx = self.index_of(image_id)
        return self.viewer.images[idx] if idx is not None else None

    def _forget(self, image_ids: list[int]):
        """閉じた画像の表示用 cache と、タイルの登録を消す。"""
        for image_id in image_ids:
            self.viewer.renderer.cache.drop(image_id)
        self.viewer.state.tile_pages.remove_images(image_ids)

    # --- 読み込み ---
    def open_files(self):
        """ファイル選択 dialog から画像を読み込む。"""
        registry = ImageLoaderRegistry.get_instance()
        custom_exts, has_wildcard = registry.get_supported_extensions()

        exts = [*STANDARD_IMAGE_EXTENSIONS, *sorted(set(custom_exts) - set(STANDARD_IMAGE_EXTENSIONS))]
        all_exts = " ".join(f"*{ext}" for ext in exts)

        # wildcard loader がある場合は "All Files" を既定の filter にする
        if has_wildcard:
            filter_str = f"All Files (*.*);;Images ({all_exts})"
        else:
            filter_str = f"Images ({all_exts});;All Files (*.*)"

        files, _ = QFileDialog.getOpenFileNames(self.viewer, "画像を開く", "", filter_str)
        self.add_and_show(files)

    def add_and_show(self, paths: Iterable[str]) -> int:
        """画像ファイルを読み込んで一覧に追加し、追加した画像の先頭を表示する。

        Returns:
            追加した画像の数。
        """
        new_count = self._load(paths)
        if new_count <= 0:
            return new_count
        state = self.viewer.state
        # タイル比較モードでは表示を変えず、画像一覧に追加するだけにする
        if state.tile_mode:
            self.update_menu()
            return new_count
        state.current_index = 0 if state.current_index is None else len(self.viewer.images) - new_count
        self.viewer.show_current_image()
        self.update_menu()
        return new_count

    def _load(self, paths: Iterable[str]) -> int:
        """画像ファイルを読み込んで images に追加する。

        loader が dict を返した場合は、各値を別の画像として追加する。

        Returns:
            追加した画像の数。
        """
        new_images = []
        failed_files = []

        for path in paths or []:
            if not path:
                continue
            try:
                load_data = load_image(path)

                # custom loader が対応できなかった場合
                if load_data is None:
                    failed_files.append((path, "カスタムローダーで処理できませんでした"))
                    continue

                path_str = str(Path(path).resolve())
                if not isinstance(load_data, dict):
                    entries = [(path_str, load_data)]
                else:
                    entries = [
                        (path_str if key in ("ORIGINAL", "ORIG", "SOURCE", "SRC") else f"{path_str}_{key}", arr)
                        for key, arr in load_data.items()
                    ]
                for entry_path, arr in entries:
                    img_data = self._make_entry(entry_path, arr, failed_files)
                    if img_data is not None:
                        new_images.append(img_data)

            except Exception as e:  # decoder・custom loader の失敗は様々なため、ファイルごとに記録してまとめて知らせる
                failed_files.append((path, str(e)))
                continue

        if failed_files:
            self._show_bulk_load_errors(failed_files)

        self.viewer.images.extend(new_images)
        return len(new_images)

    def _make_entry(self, path: str, arr: np.ndarray, failed_files: list) -> dict | None:
        """images に追加する dict を作成する。対応しない shape の場合は failed_files に追加して None を返す。"""
        if arr.ndim < 2 or arr.ndim > 3:
            failed_files.append((path, "2次元または3次元の配列が必要です"))
            return None
        if arr.ndim == 3 and arr.shape[2] not in [1, 2, 3, 4]:
            failed_files.append((path, "チャンネル数は1, 2, 3, または4である必要があります"))
            return None

        # ファイルを直接参照する配列（memmap）はメモリに読み込み、ファイルから切り離す。
        # 参照したままだと、開いている間ファイルを消したり上書きしたりできなくなる（Windows）
        if isinstance(arr, np.memmap):
            arr = np.array(arr)
        thumb_qimg = numpy_to_qimage(self.viewer.renderer.thumbnail_array(arr))
        thumb_pixmap = QPixmap.fromImage(thumb_qimg).scaled(200, 200, Qt.KeepAspectRatio, Qt.SmoothTransformation)
        return {
            "id": self._new_id(),
            "path": path,
            "array": arr,
            "thumbnail_pixmap": thumb_pixmap,
        }

    def _show_load_error(self, path: str, arr=None, error_msg: str = ""):
        """ファイルの詳細を添えて読み込みエラーを表示する。"""
        filename = Path(path).name
        details = f"ファイル名: {filename}"
        if arr is not None:
            details += f"\n配列形状: {arr.shape}\nデータ型: {arr.dtype}"
        elif Path(path).suffix.lower() == ".npy":
            # 形状と dtype は補足情報のため、npy として読めない場合は省略する
            with contextlib.suppress(OSError, ValueError):
                arr = np.load(path)
                details += f"\n配列形状: {arr.shape}\nデータ型: {arr.dtype}"
        if error_msg:
            details += f"\n\nエラー: {error_msg}"
        QMessageBox.warning(self.viewer, "画像読み込みエラー", details)

    def _show_bulk_load_errors(self, failed_files):
        """複数ファイルの読み込みエラーをまとめて表示する。"""
        if len(failed_files) == 1:
            path, error = failed_files[0]
            self._show_load_error(path, error_msg=error)
            return

        msg = f"{len(failed_files)}個のファイルの読み込みに失敗しました:\n\n"
        for path, error in failed_files[:5]:  # 先頭 5 件のみ表示する
            filename = Path(path).name
            error_short = error if len(error) < 60 else error[:57] + "..."
            msg += f"• {filename}\n  {error_short}\n\n"

        if len(failed_files) > 5:
            msg += f"... 他 {len(failed_files) - 5} 件\n\n"

        msg += "\nヒント: カスタムローダーを登録することで対応できる可能性があります。\n"
        msg += "詳細は custom_loaders/README.md を参照してください。"

        QMessageBox.warning(self.viewer, "画像読み込みエラー", msg)

    # --- 切り替え ---
    def show_image(self, idx: int):
        """idx 番目の画像を表示する。タイル比較モードでは何もしない。"""
        if self.viewer.state.tile_mode:
            return
        self.viewer.state.current_index = idx
        if 0 <= idx < len(self.viewer.images):
            self.viewer.show_current_image()
        else:
            # 画像一覧が変わっている場合は menu を更新する
            self.update_menu()

    def next_image(self):
        if self.viewer.state.tile_mode:
            self.viewer.tiles.step(1)
            return
        if not self.viewer.images:
            return
        self.viewer.state.current_index = (self.viewer.state.current_index + 1) % len(self.viewer.images)
        self.viewer.show_current_image()

    def prev_image(self):
        if self.viewer.state.tile_mode:
            self.viewer.tiles.step(-1)
            return
        if not self.viewer.images:
            return
        self.viewer.state.current_index = (self.viewer.state.current_index - 1) % len(self.viewer.images)
        self.viewer.show_current_image()

    def go_to(self, index: int):
        """index（0 始まり）の画像を表示する。タイル比較モードでは全タイルの表示位置を index にする。

        範囲外の index は端に収める。
        """
        v = self.viewer
        if v.state.tile_mode:
            v.tiles.go_to(index)
            return
        if not v.images:
            return
        self.show_image(min(max(index, 0), len(v.images) - 1))

    def position(self) -> tuple[int, int]:
        """画像送りの (今の番号（0 始まり）, 総数) を返す。タイル比較モードでは全タイル共通の表示位置。"""
        v = self.viewer
        if v.state.tile_mode:
            layout = v.state.tile_layout
            return layout.frame, layout.frame_count()
        return v.state.current_index or 0, len(v.images)

    def setup_menu(self):
        """画像 menu に画像一覧（絞り込み欄付き）を入れる。一覧は menu を開く直前に作る。"""
        v = self.viewer
        self._popup = ImageListPopup()
        self._menu_action = QWidgetAction(v.img_menu)
        self._menu_action.setDefaultWidget(self._popup)
        v.img_menu.addAction(self._menu_action)
        v.img_menu.aboutToShow.connect(self._populate_menu)
        self._popup.activated.connect(self._on_menu_activated)

    def _populate_menu(self):
        v = self.viewer
        # タイル比較モードでは一覧の表示だけにする
        self._popup.populate([img["path"] for img in v.images], v.state.current_index, not v.state.tile_mode)
        # QMenu は widget の大きさを action が変わったときにしか測り直さないため、変わったことを知らせる。
        # これがないと、画像を追加しても menu が最初に開いたときの大きさのままになり、増えた行が見えない
        self._menu_action.setVisible(False)
        self._menu_action.setVisible(True)
        QTimer.singleShot(0, self._popup.filter_edit.setFocus)

    def _on_menu_activated(self, index: int):
        self.viewer.img_menu.close()
        self.go_to(index)

    def update_menu(self):
        """メニューバー右端の画像送り・ページ送りの番号と総数、Auto Scale の checkbox を更新する。

        画像 menu の一覧は開くときに作る。
        """
        nav = getattr(self.viewer, "image_nav", None)
        if nav is not None:
            nav.set_position(*self.position())
        self.viewer.brightness_manager.update_autoscale_checkboxes()
        page_nav = getattr(self.viewer, "page_nav", None)
        if page_nav is not None:
            pages = self.viewer.state.tile_pages
            show = self.viewer.state.tile_mode
            page_nav.set_position(pages.index, pages.page_count)
            if page_nav.isVisible() != show:
                page_nav.setVisible(show)
                relayout_menubar(page_nav)

    # --- 閉じる ---
    def close_current(self):
        """表示中の画像を閉じる。"""
        v = self.viewer
        if v.state.current_index is None:
            return
        # memory を解放するため配列を明示的に削除する
        img_data = v.images[v.state.current_index]
        img_data.pop("array", None)
        del v.images[v.state.current_index]
        self._forget([img_data["id"]])
        if not v.images:
            v.state.current_index = None
            v.image_label.clear()
        else:
            v.state.current_index = min(v.state.current_index, len(v.images) - 1)
        v.show_current_image()

    def close_all(self):
        """すべての画像を閉じる。"""
        v = self.viewer
        # memory を解放するため配列を明示的に削除する
        for img_data in v.images:
            img_data.pop("array", None)
        self._forget([img["id"] for img in v.images])
        v.images.clear()
        v.state.current_index = None
        v.image_label.clear()
        v.show_current_image()
        self.update_menu()
        # 開いている解析 dialog を空にする
        v._update_analysis_dialog()

    # --- 差分画像 ---
    def show_diff_dialog(self):
        """2 枚の画像の差分画像を作成して追加する。"""
        v = self.viewer
        if len(v.images) < 2:
            QMessageBox.information(v, "差分", "比較する画像が2枚必要です。")
            return
        dlg = DiffDialog(v, image_list=v.images, default_offset=127)
        if dlg.exec() != QDialog.Accepted:
            return
        a_idx, b_idx, offset = dlg.get_result()
        if a_idx is None or b_idx is None:
            return
        a = v.images[a_idx]["array"]
        b = v.images[b_idx]["array"]
        try:
            diff = a - b + offset
            diff[diff < 0] = 0
        except ValueError:
            QMessageBox.information(v, "差分", "差分の作成に失敗しました。画像サイズや型を確認してください。")
            return

        thumb_qimg = numpy_to_qimage(v.renderer.thumbnail_array(diff))
        thumb_pixmap = QPixmap.fromImage(thumb_qimg).scaled(
            v.navigator_widget.thumbnail_label.size(), Qt.KeepAspectRatio, Qt.SmoothTransformation
        )
        v.images.append(
            {
                "id": self._new_id(),
                "path": f"diff:{a_idx + 1}-{b_idx + 1}",
                "array": diff,
                "thumbnail_pixmap": thumb_pixmap,
            }
        )
        v.state.current_index = len(v.images) - 1
        v.show_current_image()
