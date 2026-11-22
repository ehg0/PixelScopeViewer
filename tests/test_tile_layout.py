import pytest

from PixelScopeViewer.core.tile_layout import TileLayout, TilePages


def test_initial_state():
    layout = TileLayout()
    assert len(layout.stacks) == 16
    assert layout.visible_cells() == [(0, 0), (0, 1), (1, 0), (1, 1)]
    assert layout.frame_count() == 0
    assert layout.image_at((0, 0)) is None
    assert not layout.has_visible_images()


def test_step_wraps_by_longest_stack():
    layout = TileLayout()
    layout.set_stack((0, 0), [1, 2, 3])
    layout.set_stack((0, 1), [4])
    assert layout.frame_count() == 3
    assert [layout.image_at((0, 0)), layout.image_at((0, 1))] == [1, 4]
    layout.step(1)
    assert [layout.image_at((0, 0)), layout.image_at((0, 1))] == [2, None]
    layout.step(2)
    assert layout.frame == 0
    layout.step(-1)
    assert layout.frame == 2
    assert layout.visible_image_ids() == [3]


def test_step_without_images():
    layout = TileLayout()
    layout.step(1)
    assert layout.frame == 0


def test_grid_shrink_keeps_hidden_registration_by_position():
    layout = TileLayout(rows=3, cols=3)
    layout.set_stack((1, 0), [5])
    layout.set_stack((2, 2), [6, 7])
    layout.set_grid(2, 2)
    assert layout.hidden_cells() == [(2, 2)]
    # 2×2 の左下は位置で持つので残る
    assert layout.image_at((1, 0)) == 5
    assert layout.tile_number((1, 0)) == 3
    layout.set_grid(3, 3)
    assert layout.stack((2, 2)) == [6, 7]
    assert layout.tile_number((1, 0)) == 4


def test_grid_shrink_clamps_frame():
    layout = TileLayout(rows=1, cols=2)
    layout.set_stack((0, 0), [1])
    layout.set_stack((0, 1), [2, 3, 4])
    layout.step(2)
    layout.set_grid(1, 1)
    assert layout.frame == 0


def test_clear_hidden_and_cell():
    layout = TileLayout(rows=2, cols=2)
    layout.set_stack((3, 3), [1])
    layout.set_stack((0, 0), [2])
    layout.clear_hidden()
    assert layout.hidden_cells() == []
    layout.clear_cell((0, 0))
    assert layout.stack((0, 0)) == []


def test_append_and_duplicates():
    layout = TileLayout()
    layout.append((0, 0), [1, 1])
    layout.append((1, 1), [1])
    assert layout.stack((0, 0)) == [1, 1]
    assert layout.visible_image_ids() == [1, 1]


def test_remove_image_clamps_frame():
    layout = TileLayout()
    layout.set_stack((0, 0), [1, 2])
    layout.set_stack((0, 1), [2])
    layout.step(1)
    layout.remove_image(2)
    assert layout.stack((0, 0)) == [1]
    assert layout.stack((0, 1)) == []
    assert layout.frame == 0


def test_clear_all():
    layout = TileLayout()
    layout.set_stack((0, 0), [1, 2])
    layout.step(1)
    layout.clear_all()
    assert layout.frame == 0 and not layout.has_visible_images()


def test_invalid_grid_and_cell():
    layout = TileLayout()
    with pytest.raises(ValueError):
        layout.set_grid(5, 1)
    with pytest.raises(IndexError):
        layout.stack((4, 0))


def test_remove_and_retain_images():
    layout = TileLayout()
    layout.set_stack((0, 0), [1, 2, 3])
    layout.set_stack((3, 3), [2, 4])
    layout.step(2)
    layout.remove_images([3, 4])
    assert layout.stack((0, 0)) == [1, 2] and layout.stack((3, 3)) == [2]
    assert layout.frame == 1
    layout.retain_images({2})
    # 消した位置は空きにして、他のタイルとの位置を保つ
    assert layout.stack((0, 0)) == [None, 2] and layout.frame == 1


def test_go_to_clamps_to_range():
    layout = TileLayout()
    layout.set_stack((0, 0), [1, 2, 3])
    layout.set_stack((0, 1), [4, 5, 6, 7, 8])
    layout.go_to(3)
    assert layout.frame == 3
    assert [layout.image_at((0, 0)), layout.image_at((0, 1))] == [None, 7]
    layout.go_to(99)
    assert layout.frame == 4
    layout.go_to(-5)
    assert layout.frame == 0


def test_go_to_without_images():
    layout = TileLayout()
    layout.go_to(3)
    assert layout.frame == 0


def test_place_at_skips_to_frame():
    layout = TileLayout()
    layout.set_stack((0, 0), list(range(10, 20)))
    layout.set_stack((0, 1), [1])
    layout.go_to(4)
    layout.place_at((0, 1), [5])
    assert layout.stack((0, 1)) == [1, None, None, None, 5]
    assert layout.image_at((0, 1)) == 5
    layout.go_to(2)
    assert layout.image_at((0, 1)) is None


def test_place_at_multiple_fills_blanks_and_inserts():
    layout = TileLayout()
    layout.set_stack((0, 0), list(range(10, 20)))
    layout.set_stack((0, 1), [1, None, None, 4])
    layout.go_to(1)
    layout.place_at((0, 1), [7, 8, 9])
    # 空き 2 つを埋め、登録済みの 4 の前に 9 を挿入する
    assert layout.stack((0, 1)) == [1, 7, 8, 9, 4]


def test_place_at_empty_stack():
    layout = TileLayout()
    layout.set_stack((0, 0), [1, 2, 3])
    layout.go_to(2)
    layout.place_at((1, 1), [5, 6])
    assert layout.stack((1, 1)) == [None, None, 5, 6]
    assert layout.frame_count() == 4


def test_remove_keeps_blank_and_trims_tail():
    layout = TileLayout()
    layout.set_stack((0, 0), [1, 2, 3])
    layout.set_stack((0, 1), [4, None, 5])
    layout.remove_images([2, 5])
    assert layout.stack((0, 0)) == [1, None, 3]
    assert layout.stack((0, 1)) == [4]


def test_set_stack_trims_tail_blanks():
    layout = TileLayout(stacks=[[1, None, None], [None]])
    assert layout.stack((0, 0)) == [1] and layout.stack((0, 1)) == []
    layout.set_stack((0, 0), [None, 2, None])
    assert layout.stack((0, 0)) == [None, 2]
    assert layout.frame_count() == 2


def test_pages_add_remove_step():
    pages = TilePages([TileLayout(rows=3, cols=1)])
    pages.current.set_stack((0, 0), [1])
    assert pages.add() == 1
    assert (pages.pages[1].rows, pages.pages[1].cols) == (3, 1)
    assert not pages.pages[1].has_visible_images()
    pages.step(1)
    assert pages.index == 1
    pages.step(1)
    assert pages.index == 0
    pages.step(-1)
    assert pages.index == 1
    pages.go_to(9)
    assert pages.index == 1
    pages.remove(1)
    assert pages.index == 0 and pages.page_count == 1
    pages.remove(0)
    assert pages.page_count == 1


def test_pages_remove_before_current_keeps_page():
    pages = TilePages([TileLayout(name="a"), TileLayout(name="b"), TileLayout(name="c")], index=2)
    pages.remove(0)
    assert pages.current.name == "c"


def test_pages_frame_is_per_page():
    pages = TilePages([TileLayout(), TileLayout()])
    pages.pages[0].set_stack((0, 0), [1, 2, 3])
    pages.pages[1].set_stack((0, 0), [4, 5])
    pages.current.go_to(2)
    pages.step(1)
    assert pages.current.frame == 0
    pages.step(1)
    assert pages.current.frame == 2


def test_pages_remove_images_all_pages():
    pages = TilePages([TileLayout(), TileLayout()])
    pages.pages[0].set_stack((0, 0), [1, 2])
    pages.pages[1].set_stack((0, 0), [2, 3])
    pages.remove_images([2])
    assert pages.pages[0].stack((0, 0)) == [1]
    assert pages.pages[1].stack((0, 0)) == [None, 3]
    assert pages.has_visible_images()
