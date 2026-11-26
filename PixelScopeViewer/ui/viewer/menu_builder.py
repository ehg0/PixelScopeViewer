"""ImageViewer の menu と keyboard shortcut。"""

from PySide6.QtCore import Qt
from PySide6.QtGui import QAction
from PySide6.QtWidgets import QCheckBox, QHBoxLayout, QWidget

from PixelScopeViewer.core.constants import MAX_ZOOM_SCALE, MIN_ZOOM_SCALE, ZOOM_STEP
from PixelScopeViewer.ui.viewer.widgets.image_nav import ImageNavBar


def create_menus(viewer):
    """ImageViewer の menu と keyboard shortcut を作成する。"""
    menubar = viewer.menuBar()

    file_menu = menubar.addMenu("ファイル")
    file_menu.addAction(
        QAction("画像ファイルを開く...", viewer, shortcut="Ctrl+O", triggered=viewer.image_list.open_files)
    )
    file_menu.addSeparator()
    file_menu.addAction(QAction("画像全体をROI", viewer, shortcut="Ctrl+A", triggered=viewer.select_all))
    file_menu.addAction(
        QAction("ROI領域の画像をコピー", viewer, shortcut="Ctrl+C", triggered=viewer.copy_roi_to_clipboard)
    )
    file_menu.addAction(QAction("ROI一覧を保存...", viewer, triggered=viewer.roi_list.save_dialog))
    file_menu.addAction(QAction("ROI一覧を読み込み...", viewer, triggered=viewer.roi_list.load_dialog))
    file_menu.addSeparator()

    viewer.close_current_action = QAction("閉じる", viewer, shortcut="Ctrl+W")
    viewer.close_current_action.setShortcutContext(Qt.WindowShortcut)
    viewer.close_current_action.triggered.connect(viewer.image_list.close_current)
    viewer.addAction(viewer.close_current_action)
    file_menu.addAction(viewer.close_current_action)

    viewer.close_all_action = QAction("すべて閉じる", viewer, shortcut="Ctrl+Shift+W")
    viewer.close_all_action.setShortcutContext(Qt.WindowShortcut)
    viewer.close_all_action.triggered.connect(viewer.image_list.close_all)
    viewer.addAction(viewer.close_all_action)
    file_menu.addAction(viewer.close_all_action)

    file_menu.addSeparator()
    viewer.reboot_action = QAction("再起動", viewer)
    viewer.reboot_action.triggered.connect(viewer.reboot)
    viewer.addAction(viewer.reboot_action)
    file_menu.addAction(viewer.reboot_action)

    # 複数の menu と window shortcut で共用する action は、menu より先に作成する
    viewer.show_analysis_action = QAction("解析ビュー", viewer, shortcut="A")
    viewer.show_analysis_action.setShortcutContext(Qt.WindowShortcut)
    viewer.show_analysis_action.triggered.connect(lambda: viewer.show_analysis_dialog())
    viewer.addAction(viewer.show_analysis_action)
    viewer.new_analysis_action = QAction("新しい解析ビュー", viewer, shortcut="Shift+A")
    viewer.new_analysis_action.setShortcutContext(Qt.WindowShortcut)
    viewer.new_analysis_action.triggered.connect(lambda: viewer.new_analysis_dialog())
    viewer.addAction(viewer.new_analysis_action)

    viewer.show_display_settings_action = QAction("表示設定", viewer, shortcut="D")
    viewer.show_display_settings_action.setShortcutContext(Qt.WindowShortcut)
    viewer.show_display_settings_action.triggered.connect(lambda: viewer.brightness_manager.show_brightness_dialog())
    viewer.addAction(viewer.show_display_settings_action)

    viewer.show_annotations_action = QAction("特徴量表示", viewer, shortcut="Ctrl+Shift+T")
    viewer.show_annotations_action.setShortcutContext(Qt.WindowShortcut)
    viewer.show_annotations_action.triggered.connect(lambda: viewer.show_annotations_dialog())
    viewer.addAction(viewer.show_annotations_action)

    viewer.add_roi_action = QAction("ROIを登録", viewer, shortcut="R")
    viewer.add_roi_action.setShortcutContext(Qt.WindowShortcut)
    viewer.add_roi_action.triggered.connect(lambda: viewer.roi_list.add_current())
    viewer.addAction(viewer.add_roi_action)

    viewer.next_image_action = QAction("次の画像", viewer, shortcut="n")
    viewer.next_image_action.setShortcutContext(Qt.WindowShortcut)
    viewer.next_image_action.triggered.connect(viewer.image_list.next_image)
    viewer.addAction(viewer.next_image_action)

    viewer.prev_image_action = QAction("前の画像", viewer, shortcut="b")
    viewer.prev_image_action.setShortcutContext(Qt.WindowShortcut)
    viewer.prev_image_action.triggered.connect(viewer.image_list.prev_image)
    viewer.addAction(viewer.prev_image_action)

    viewer.zoom_in_action = QAction("拡大", viewer, shortcut="+")
    viewer.zoom_in_action.setShortcutContext(Qt.WindowShortcut)
    viewer.zoom_in_action.triggered.connect(
        lambda: viewer.zoom_manager.set_zoom(min(viewer.state.scale * ZOOM_STEP, MAX_ZOOM_SCALE))
    )
    viewer.addAction(viewer.zoom_in_action)

    viewer.zoom_out_action = QAction("縮小", viewer, shortcut="-")
    viewer.zoom_out_action.setShortcutContext(Qt.WindowShortcut)
    viewer.zoom_out_action.triggered.connect(
        lambda: viewer.zoom_manager.set_zoom(max(viewer.state.scale / ZOOM_STEP, MIN_ZOOM_SCALE))
    )
    viewer.addAction(viewer.zoom_out_action)

    viewer.img_menu = menubar.addMenu("画像")
    viewer.image_list.setup_menu()

    # タイル比較モードのページ送り。1 枚表示では無効にして、PageUp / PageDown を画像の scroll に使う
    viewer.next_page_action = QAction("次のページ", viewer, shortcut="PgDown")
    viewer.next_page_action.setShortcutContext(Qt.WindowShortcut)
    viewer.next_page_action.triggered.connect(lambda: viewer.tiles.step_page(1))
    viewer.addAction(viewer.next_page_action)
    viewer.prev_page_action = QAction("前のページ", viewer, shortcut="PgUp")
    viewer.prev_page_action.setShortcutContext(Qt.WindowShortcut)
    viewer.prev_page_action.triggered.connect(lambda: viewer.tiles.step_page(-1))
    viewer.addAction(viewer.prev_page_action)

    # メニューバーの右端に Auto Scale の checkbox、ページ送り（タイル比較モードだけ）、画像送り（◀ 番号 ▶）を置く。
    # 画像の表示エリアを狭めないよう、メニューバーの行の空きを使う
    corner = QWidget(menubar)
    corner_layout = QHBoxLayout(corner)
    corner_layout.setContentsMargins(0, 0, 0, 0)
    corner_layout.setSpacing(12)

    def focus_image():
        viewer.image_label.setFocus()

    # Auto Scale・Use Current ROI（表示設定 dialog の同名の checkbox と連動する）
    viewer.auto_scale_cb_top = QCheckBox("Auto Scale")
    viewer.auto_scale_cb_top.setToolTip(
        "表示中の画像（タイル比較モードでは active タイル）の最小値・最大値を offset・upper level にする。"
        "表示設定 > 輝度調整の Auto Scale (min-max) と同じ"
    )
    viewer.use_roi_cb_top = QCheckBox("Use Current ROI")
    viewer.use_roi_cb_top.setToolTip("Auto Scale の最小値・最大値を編集中の ROI の中で求める")

    def on_autoscale_toggled(_checked):
        viewer.brightness_manager.set_autoscale_options(
            viewer.auto_scale_cb_top.isChecked(), viewer.use_roi_cb_top.isChecked()
        )

    autoscale_box = QWidget()
    autoscale_layout = QHBoxLayout(autoscale_box)
    autoscale_layout.setContentsMargins(0, 0, 0, 0)
    autoscale_layout.setSpacing(8)
    for cb in (viewer.auto_scale_cb_top, viewer.use_roi_cb_top):
        cb.setFont(menubar.font())
        # click しても画像のキー操作（矢印キーでの ROI の移動など）を奪わないよう、フォーカスを取らない
        cb.setFocusPolicy(Qt.NoFocus)
        cb.toggled.connect(on_autoscale_toggled)
        autoscale_layout.addWidget(cb)

    viewer.page_nav = ImageNavBar(viewer.prev_page_action, viewer.next_page_action, focus_image, prefix="page")
    viewer.page_nav.jump_requested.connect(lambda i: viewer.tiles.go_to_page(i))
    viewer.page_nav.setVisible(False)
    viewer.image_nav = ImageNavBar(viewer.prev_image_action, viewer.next_image_action, focus_image)
    viewer.image_nav.jump_requested.connect(viewer.image_list.go_to)
    corner_layout.addWidget(autoscale_box)
    corner_layout.addWidget(viewer.page_nav)
    corner_layout.addWidget(viewer.image_nav)
    menubar.setCornerWidget(corner, Qt.TopRightCorner)
    viewer.image_list.update_menu()

    view_menu = menubar.addMenu("表示")
    view_menu.addAction(viewer.show_display_settings_action)
    view_menu.addSeparator()
    view_menu.addAction(viewer.zoom_in_action)
    view_menu.addAction(viewer.zoom_out_action)

    analysis = menubar.addMenu("解析")
    analysis.addAction(viewer.show_analysis_action)
    analysis.addAction(viewer.new_analysis_action)
    analysis.addAction(viewer.add_roi_action)
    analysis.addSeparator()
    analysis.addAction(viewer.show_annotations_action)
    analysis.addSeparator()
    analysis.addAction(QAction("差分画像表示", viewer, triggered=lambda: viewer.image_list.show_diff_dialog()))
    analysis.addSeparator()
    viewer.tile_mode_action = QAction("タイル比較モード", viewer, shortcut="T", checkable=True)
    viewer.tile_mode_action.setShortcutContext(Qt.WindowShortcut)
    viewer.tile_mode_action.triggered.connect(lambda _checked: viewer.toggle_tile_mode())
    viewer.addAction(viewer.tile_mode_action)
    analysis.addAction(viewer.tile_mode_action)
    viewer.tile_register_action = QAction("タイルへの画像登録...", viewer, shortcut="Shift+T")
    viewer.tile_register_action.setShortcutContext(Qt.WindowShortcut)
    viewer.tile_register_action.triggered.connect(lambda: viewer.show_tile_register_dialog())
    viewer.addAction(viewer.tile_register_action)
    analysis.addAction(viewer.tile_register_action)
    analysis.addAction(viewer.next_page_action)
    analysis.addAction(viewer.prev_page_action)
    viewer.update_tile_actions()

    help_menu = menubar.addMenu("ヘルプ")
    help_menu.addAction(QAction("ヘルプ / ショートカット", viewer, triggered=viewer.help_dialog.show))
    help_menu.addAction(QAction("現在の状態をコピー", viewer, triggered=viewer.copy_state_to_clipboard))

    _create_global_shortcuts(viewer)


def _create_global_shortcuts(viewer):
    """menu に表示しない keyboard shortcut を作成する。"""
    viewer.reset_brightness_action = QAction(viewer)
    viewer.reset_brightness_action.setShortcut("Ctrl+R")
    viewer.reset_brightness_action.setShortcutContext(Qt.WindowShortcut)
    viewer.reset_brightness_action.triggered.connect(viewer.brightness_manager.reset_brightness_settings)
    viewer.addAction(viewer.reset_brightness_action)

    viewer.left_gain_adjust_action = QAction(viewer)
    viewer.left_gain_adjust_action.setShortcut("<")
    viewer.left_gain_adjust_action.setShortcutContext(Qt.WindowShortcut)
    viewer.left_gain_adjust_action.triggered.connect(lambda: viewer.brightness_manager.adjust_gain_step(-1))
    viewer.addAction(viewer.left_gain_adjust_action)

    viewer.right_gain_adjust_action = QAction(viewer)
    viewer.right_gain_adjust_action.setShortcut(">")
    viewer.right_gain_adjust_action.setShortcutContext(Qt.WindowShortcut)
    viewer.right_gain_adjust_action.triggered.connect(lambda: viewer.brightness_manager.adjust_gain_step(1))
    viewer.addAction(viewer.right_gain_adjust_action)

    viewer.fit_toggle_action = QAction(viewer)
    viewer.fit_toggle_action.setShortcut("f")
    viewer.fit_toggle_action.setShortcutContext(Qt.WindowShortcut)
    viewer.fit_toggle_action.triggered.connect(viewer.zoom_manager.toggle_fit_zoom)
    viewer.addAction(viewer.fit_toggle_action)
