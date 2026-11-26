"""keyboard shortcut のヘルプ dialog。"""

from PySide6.QtWidgets import QDialog, QTextEdit, QVBoxLayout

from PixelScopeViewer.ui.common import defaults


class HelpDialog(QDialog):
    """keyboard shortcut の一覧を表示する dialog。"""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("ヘルプ / キーボードショートカット")
        self.resize(*defaults.HELP_DIALOG_SIZE)

        text = QTextEdit(self)
        text.setReadOnly(True)

        content = (
            "PixelScopeViewer ヘルプ\n"
            "================================\n\n"
            "[基本操作]\n"
            "  Ctrl+O : 画像を開く\n"
            "  n / b  : 次 / 前 の画像\n"
            "  ◀ / ▶ (メニューバー右端) : 前 / 次 の画像。番号欄に番号を入力して Enter でジャンプ\n"
            "  画像メニュー : 画像一覧 (番号: パス)。絞り込み欄で検索、クリックで表示\n"
            "  Auto Scale / Use Current ROI (メニューバー右端) : 表示設定の Auto Scale と連動。"
            "表示中の画像 (ROI 内) の最小値・最大値で表示\n"
            "  + / - / Ctrl+ホイール : ズームイン / ズームアウト\n"
            "  f      : Fit / 直前ズーム率トグル\n"
            "  < / >  : ゲイン 0.5x / 2x (表示輝度)\n"
            "  Ctrl+R : 明るさリセット\n"
            "  Ctrl+A : 画像全域をROIに設定\n"
            "  Ctrl+C : ROI矩形をコピー\n"
            "  矢印キー / Shift+矢印 : ROIを1px / 10px移動\n"
            "  R      : ROIをROI一覧に登録 (一覧は Info > ROI List)\n"
            "  Ctrl+W : 現在画像を閉じる / Ctrl+Shift+W : 全画像閉じる\n\n"
            "[ダイアログ表示]\n"
            "  D : 表示設定 (チャンネル毎の色/表示ゲイン・オフセット)\n"
            "  A : 解析ビュー (メタデータ/プロファイル/ヒスト。開いていれば1番目を前面に)\n"
            "  Shift+A : 解析ビューを新しいウィンドウで開く (2つ目以降)\n"
            "  T : タイル比較モード / 1枚表示の切り替え (初回はタイルへの画像登録)\n"
            "  Shift+T : タイルへの画像登録\n"
            "  Ctrl+Shift+T : 特徴量表示\n\n"
            "[タイル比較モード]\n"
            "  n / b  : 全タイルの画像を一緒に送る (一番長いタイルを基準に一周。◀ ▶ と番号欄の番号は表示位置)\n"
            "  クリック : そのタイルを active にする (表示設定・特徴量・コピー・閉じるの対象)\n"
            "  タイルへ drop : 画像一覧とそのタイルの登録の末尾に追加 / タイルの外へ drop : 画像一覧に追加\n"
            "  空欄のタイルへ drop : 今の表示位置に置く (間は空き)。Ctrl+drop は空きを作らず末尾に追加\n"
            "  PageDown / PageUp : 次 / 前 のページ (ページごとにグリッド・登録・表示位置を持つ)\n"
            "  page ◀ ▶ (メニューバー右端) : ページ送り。番号欄に番号を入力して Enter でジャンプ\n"
            "  Info > Pages : ページ一覧。Name を double click で名前を編集、他の列の double click でそのページを表示\n"
            "  Shift+T (解析 > タイルへの画像登録) : 登録内容の編集 (ページの追加・削除、空きの挿入)\n\n"
            "[注意点]\n"
            "  - 詳しい使い方はREADMEを参照してください。\n\n"
        )
        text.setPlainText(content)

        layout = QVBoxLayout(self)
        layout.addWidget(text)
