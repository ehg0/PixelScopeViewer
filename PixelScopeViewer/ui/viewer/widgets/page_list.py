"""タイル比較モードのページ一覧の table と操作 button。"""

from PySide6.QtCore import Qt, QTimer
from PySide6.QtWidgets import (
    QAbstractItemView,
    QHBoxLayout,
    QHeaderView,
    QMessageBox,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from PixelScopeViewer.ui.viewer.widgets.image_nav import marker_icon

_HEADERS = ["No", "Name", "Grid", "枚数"]
_NAME_COLUMN = 1


class PageListWidget(QWidget):
    """ページの番号・名前・グリッド・枚数を一覧で表示する。

    Name は double click で編集し、他の列の double click でそのページを表示する。
    表示中のページの行は ● 印と太字にする。
    """

    def __init__(self, viewer):
        super().__init__()
        self.viewer = viewer
        self._updating = False  # 再入防止の flag

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 4, 0, 0)

        self.add_btn = QPushButton("追加")
        self.add_btn.setToolTip("今のページと同じグリッドの空のページを末尾に追加")
        self.add_btn.clicked.connect(lambda: viewer.tiles.add_page())
        self.remove_btn = QPushButton("削除")
        self.remove_btn.setToolTip("選択中のページを削除")
        self.remove_btn.clicked.connect(self._remove_selected)
        self.register_btn = QPushButton("登録...")
        self.register_btn.setToolTip("タイルへの画像登録 (Shift+T)")
        self.register_btn.clicked.connect(lambda: viewer.show_tile_register_dialog())
        buttons = QHBoxLayout()
        for b in (self.add_btn, self.remove_btn, self.register_btn):
            buttons.addWidget(b)
        layout.addLayout(buttons)

        self.table = QTableWidget(0, len(_HEADERS))
        self.table.setHorizontalHeaderLabels(_HEADERS)
        self.table.verticalHeader().setVisible(False)
        self.table.verticalHeader().setDefaultSectionSize(18)
        self.table.setEditTriggers(QAbstractItemView.DoubleClicked)
        self.table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.SingleSelection)
        self.table.setToolTip(
            "Name は double click で編集、他の列の double click でそのページを表示します（PageDown / PageUp で送る）"
        )
        self.table.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        header = self.table.horizontalHeader()
        header.setStretchLastSection(False)
        for col in range(len(_HEADERS)):
            mode = QHeaderView.Stretch if col == _NAME_COLUMN else QHeaderView.ResizeToContents
            header.setSectionResizeMode(col, mode)
        self.table.itemChanged.connect(self._on_item_changed)
        self.table.cellDoubleClicked.connect(self._on_double_clicked)
        layout.addWidget(self.table, 1)

        viewer.tile_pages_changed.connect(self.refresh)
        self.refresh()

    def refresh(self):
        """viewer.state.tile_pages の内容を table に反映する。

        cell の item は使い回し、値が変わった cell だけを書き換える（編集中の editor を閉じないため）。
        """
        pages = self.viewer.state.tile_pages
        marker, blank = marker_icon(True), marker_icon(False)
        self._updating = True
        try:
            self.table.setRowCount(pages.page_count)
            for row, page in enumerate(pages.pages):
                current = row == pages.index
                values = (str(row + 1), page.name, f"{page.rows}×{page.cols}", str(page.frame_count()))
                for col, value in enumerate(values):
                    item = self._item(row, col)
                    if item.text() != value:
                        item.setText(value)
                    font = item.font()
                    if font.bold() != current:
                        font.setBold(current)
                        item.setFont(font)
                self.table.item(row, 0).setIcon(marker if current else blank)
        finally:
            self._updating = False
        self.remove_btn.setEnabled(pages.page_count > 1)

    def _item(self, row: int, col: int) -> QTableWidgetItem:
        """cell の item を返す。なければ作る。"""
        item = self.table.item(row, col)
        if item is None:
            item = QTableWidgetItem()
            flags = Qt.ItemIsEnabled | Qt.ItemIsSelectable
            if col == _NAME_COLUMN:
                flags |= Qt.ItemIsEditable
            else:
                item.setTextAlignment(Qt.AlignRight | Qt.AlignVCenter)
            item.setFlags(flags)
            self.table.setItem(row, col, item)
        return item

    def _on_item_changed(self, item: QTableWidgetItem):
        if self._updating or item.column() != _NAME_COLUMN:
            return
        row, name = item.row(), item.text()
        # 編集の確定処理の途中で table を書き換えないよう、反映は event loop に戻ってから行う
        QTimer.singleShot(0, lambda: self.viewer.tiles.rename_page(row, name))

    def _on_double_clicked(self, row: int, col: int):
        if col != _NAME_COLUMN:
            self.viewer.tiles.go_to_page(row)

    def _remove_selected(self):
        rows = self.table.selectionModel().selectedRows()
        row = rows[0].row() if rows else self.viewer.state.tile_pages.index
        page = self.viewer.state.tile_pages.pages[row]
        label = f"ページ {row + 1}" + (f"「{page.name}」" if page.name else "")
        answer = QMessageBox.question(self, "ページ", f"{label} を削除します。よろしいですか？")
        if answer == QMessageBox.Yes:
            self.viewer.tiles.remove_page(row)
