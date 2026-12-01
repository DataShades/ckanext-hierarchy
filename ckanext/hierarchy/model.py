from __future__ import annotations

from bisect import bisect_right
from typing import Any

from ckan import model


class GroupTreeNode(dict):
    """Represents a group in a tree, used when rendering the tree.

    Is a dict, with links to child GroupTreeNodes, so that it is already
    'dictized' for output from the logic layer.
    """

    def __init__(self, group_dict: dict[str, Any]) -> None:
        dict.__init__(self)
        self.update(group_dict)
        self["highlighted"] = False
        self["children"] = []
        # self._children_titles has a 1:1 relationship with values in
        # self.['children'], and is used to help keep them sorted by title
        self._children_titles: list[str] = []

    def add_child_node(self, child_node: GroupTreeNode) -> None:
        """Adds the child GroupTreeNode to this node, keeping the children sorted by title."""
        title = child_node["title"]
        insert_index = bisect_right(self._children_titles, title)
        self["children"].insert(insert_index, child_node)
        self._children_titles.insert(insert_index, title)

    def highlight(self) -> None:
        """Flag this group to indicate it should be shown highlighted when rendered."""
        self["highlighted"] = True


def group_dictize(group: model.Group) -> dict[str, Any]:
    """Convert a Group object into a dict suitable for GroupTreeNode.

    Much simpler and quicker to do this than run than the full package_show.
    """
    return {"id": group.id, "name": group.name, "title": group.title, "type": group.type}
