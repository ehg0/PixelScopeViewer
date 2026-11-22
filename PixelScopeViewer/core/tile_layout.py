"""タイル比較モードのページと、各ページの登録内容（マスごとの画像 id のリスト）・グリッド・表示位置（Qt 非依存）。"""

from dataclasses import dataclass, field

Cell = tuple[int, int]


def _trim(stack: list[int | None]):
    """末尾の空き（None）を消す。"""
    while stack and stack[-1] is None:
        stack.pop()


@dataclass
class TileLayout:
    """最大グリッド分のマスの登録リストと、表示するグリッド・表示位置 frame を持つ。

    登録はマスの位置 (行, 列) で持ち、グリッドを小さくしても外れたマスの登録は残す。
    登録リストの None は空き（その表示位置では空欄）。末尾には空きを置かない。

    Attributes:
        max_rows: 行数の上限。
        max_cols: 列数の上限。
        rows: 表示する行数。
        cols: 表示する列数。
        frame: 全タイル共通の表示位置（n / b で進める index）。
        stacks: 行優先で並べた、マスごとの画像 id のリスト。
        name: ページ名（確認用のメモ）。
    """

    max_rows: int = 4
    max_cols: int = 4
    rows: int = 2
    cols: int = 2
    frame: int = 0
    stacks: list[list[int | None]] = field(default_factory=list)
    name: str = ""

    def __post_init__(self):
        n = self.max_rows * self.max_cols
        self.stacks = [list(s) for s in self.stacks[:n]] + [[] for _ in range(n - len(self.stacks))]
        for s in self.stacks:
            _trim(s)
        self.set_grid(self.rows, self.cols)

    def _index(self, cell: Cell) -> int:
        r, c = cell
        if not (0 <= r < self.max_rows and 0 <= c < self.max_cols):
            raise IndexError(f"cell {cell} is outside {self.max_rows}x{self.max_cols}")
        return r * self.max_cols + c

    # --- グリッド ---
    def set_grid(self, rows: int, cols: int):
        """表示するグリッドを変える。表示位置は新しいグリッドの範囲に収める。"""
        if not (1 <= rows <= self.max_rows and 1 <= cols <= self.max_cols):
            raise ValueError(f"grid {rows}x{cols} is outside 1..{self.max_rows}x1..{self.max_cols}")
        self.rows, self.cols = rows, cols
        self._clamp_frame()

    def visible_cells(self) -> list[Cell]:
        """表示中のマスを行優先で返す。"""
        return [(r, c) for r in range(self.rows) for c in range(self.cols)]

    def is_visible(self, cell: Cell) -> bool:
        return 0 <= cell[0] < self.rows and 0 <= cell[1] < self.cols

    def tile_number(self, cell: Cell) -> int:
        """今のグリッドでの行優先の番号（1 始まり）を返す。"""
        return cell[0] * self.cols + cell[1] + 1

    # --- 登録 ---
    def stack(self, cell: Cell) -> list[int | None]:
        """マスの登録リスト（copy）を返す。None は空き。"""
        return list(self.stacks[self._index(cell)])

    def set_stack(self, cell: Cell, image_ids: list[int | None]):
        s = list(image_ids)
        _trim(s)
        self.stacks[self._index(cell)] = s
        self._clamp_frame()

    def append(self, cell: Cell, image_ids: list[int]):
        """マスの登録リストの末尾に追加する。"""
        self.stacks[self._index(cell)].extend(image_ids)

    def place_at(self, cell: Cell, image_ids: list[int]):
        """表示位置 frame から順に、マスの登録リストへ置く。

        末尾より後の位置は間を空きにして置き、空きは埋め、登録済みの位置に当たったらその前に挿入する。
        """
        s = self.stacks[self._index(cell)]
        pos = self.frame
        for image_id in image_ids:
            if pos >= len(s):
                s.extend([None] * (pos - len(s)))
                s.append(image_id)
            elif s[pos] is None:
                s[pos] = image_id
            else:
                s.insert(pos, image_id)
            pos += 1

    def clear_cell(self, cell: Cell):
        self.set_stack(cell, [])

    def clear_all(self):
        for s in self.stacks:
            s.clear()
        self.frame = 0

    def hidden_cells(self) -> list[Cell]:
        """表示していないマスのうち、登録があるマスを返す。"""
        return [
            (r, c)
            for r in range(self.max_rows)
            for c in range(self.max_cols)
            if not self.is_visible((r, c)) and self.stacks[self._index((r, c))]
        ]

    def clear_hidden(self):
        """表示していないマスの登録を消す。"""
        for cell in self.hidden_cells():
            self.stacks[self._index(cell)].clear()

    def remove_image(self, image_id: int):
        """全マスの登録リストから画像 id を消す。"""
        self.remove_images([image_id])

    def remove_images(self, image_ids):
        """全マスの登録リストから画像 id を消す。他のタイルとの位置を保つため、消した位置は空きにする。"""
        removed = set(image_ids)
        self._replace_with_blank(lambda i: i in removed)

    def retain_images(self, image_ids):
        """全マスの登録リストから、image_ids にない画像 id を消す（消した位置は空きにする）。"""
        kept = set(image_ids)
        self._replace_with_blank(lambda i: i not in kept)

    def _replace_with_blank(self, drop):
        for s in self.stacks:
            s[:] = [None if i is not None and drop(i) else i for i in s]
            _trim(s)
        self._clamp_frame()

    def has_visible_images(self) -> bool:
        return self.frame_count() > 0

    # --- 表示位置 ---
    def frame_count(self) -> int:
        """表示中のマスの登録リストのうち、一番長いものの長さを返す。"""
        return max((len(self.stacks[self._index(cell)]) for cell in self.visible_cells()), default=0)

    def image_at(self, cell: Cell) -> int | None:
        """マスに表示する画像 id を返す。登録リストが表示位置に届かない場合は None。"""
        s = self.stacks[self._index(cell)]
        return s[self.frame] if self.frame < len(s) else None

    def visible_image_ids(self) -> list[int]:
        """表示中のタイルの画像 id を行優先で返す（空欄は除き、重複は残す）。"""
        return [i for cell in self.visible_cells() if (i := self.image_at(cell)) is not None]

    def step(self, delta: int):
        """表示位置を delta だけ進める。一番長い登録リストを基準に一周する。"""
        n = self.frame_count()
        self.frame = (self.frame + delta) % n if n else 0

    def go_to(self, frame: int):
        """表示位置を frame（0 始まり）にする。範囲外の値は端に収める。"""
        n = self.frame_count()
        self.frame = min(max(frame, 0), n - 1) if n else 0

    def _clamp_frame(self):
        n = self.frame_count()
        self.frame = min(self.frame, n - 1) if n else 0


@dataclass
class TilePages:
    """タイル比較モードのページの並び。ページごとにグリッド・登録内容・表示位置を持つ。

    Attributes:
        pages: ページ。1 つ以上。
        index: 表示中のページの index。
    """

    pages: list[TileLayout] = field(default_factory=list)
    index: int = 0

    def __post_init__(self):
        if not self.pages:
            self.pages = [TileLayout()]
        self.index = min(max(self.index, 0), len(self.pages) - 1)

    @property
    def current(self) -> TileLayout:
        return self.pages[self.index]

    @property
    def page_count(self) -> int:
        return len(self.pages)

    def add(self) -> int:
        """表示中のページと同じグリッドの空のページを末尾に足し、その index を返す。"""
        cur = self.current
        self.pages.append(TileLayout(cur.max_rows, cur.max_cols, cur.rows, cur.cols))
        return len(self.pages) - 1

    def remove(self, index: int):
        """ページを消す。最後の 1 ページは消さない。"""
        if len(self.pages) <= 1 or not 0 <= index < len(self.pages):
            return
        del self.pages[index]
        if index < self.index or self.index >= len(self.pages):
            self.index -= 1

    def step(self, delta: int):
        """表示するページを delta だけ進める（一周する）。"""
        self.index = (self.index + delta) % len(self.pages)

    def go_to(self, index: int):
        """表示するページを index にする。範囲外の値は端に収める。"""
        self.index = min(max(index, 0), len(self.pages) - 1)

    def remove_images(self, image_ids):
        """全ページの登録から画像 id を消す（消した位置は空きにする）。"""
        for page in self.pages:
            page.remove_images(image_ids)

    def retain_images(self, image_ids):
        for page in self.pages:
            page.retain_images(image_ids)

    def has_visible_images(self) -> bool:
        """どれかのページの表示中のマスに画像があるか。"""
        return any(page.has_visible_images() for page in self.pages)
