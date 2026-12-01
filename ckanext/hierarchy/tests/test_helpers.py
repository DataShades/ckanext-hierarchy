from unittest import mock

import pytest

from ckan import model
from ckan.tests import factories

from ckanext.hierarchy import helpers


@pytest.mark.usefixtures("clean_db")
class TestGroupTreeGetLongname:
    def test_organization_longname(self):
        org = factories.Organization(
            extras=[{"key": "longname", "value": "Long Org Name"}])
        assert helpers.group_tree_get_longname(org["name"]) == "Long Org Name"
        assert helpers.group_tree_get_longname(org["id"]) == "Long Org Name"

    def test_group_longname(self):
        group = factories.Group(
            extras=[{"key": "longname", "value": "Long Group Name"}])
        assert helpers.group_tree_get_longname(
            group["name"], type_="group") == "Long Group Name"

    def test_default_when_not_set(self):
        org = factories.Organization()
        assert helpers.group_tree_get_longname(org["name"]) == ""
        assert helpers.group_tree_get_longname(
            org["name"], default="fallback") == "fallback"

    def test_default_when_missing(self):
        assert helpers.group_tree_get_longname(
            "not-there", default="fallback") == "fallback"

    def test_does_not_query_search_index(self):
        org = factories.Organization(
            extras=[{"key": "longname", "value": "Long Org Name"}])
        with mock.patch(
            "ckan.lib.search.query.PackageSearchQuery.run"
        ) as run:
            helpers.group_tree_get_longname(org["name"])
        run.assert_not_called()


def _make_child(child, parent):
    model.Session.add(model.Member(
        group=model.Group.get(child["id"]), table_id=parent["id"],
        table_name="group", capacity="parent"))
    model.Session.commit()


@pytest.mark.usefixtures("clean_db")
class TestGroupTreeParents:
    @pytest.fixture
    def tree(self):
        top = factories.Organization(name="top", title="Top")
        middle = factories.Organization(name="middle", title="Middle")
        leaf = factories.Organization(name="leaf", title="Leaf")
        _make_child(middle, top)
        _make_child(leaf, middle)
        return top, middle, leaf

    def test_parents_from_top_to_direct_parent(self, tree):
        top, middle, leaf = tree
        parents = helpers.group_tree_parents(leaf["name"])
        assert [p["name"] for p in parents] == ["top", "middle"]
        assert [p["title"] for p in parents] == ["Top", "Middle"]
        assert parents[0]["id"] == top["id"]
        assert parents[0]["display_name"] == "Top"

    def test_accepts_id(self, tree):
        _, _, leaf = tree
        parents = helpers.group_tree_parents(leaf["id"])
        assert [p["name"] for p in parents] == ["top", "middle"]

    def test_top_level_has_no_parents(self, tree):
        assert helpers.group_tree_parents("top") == []

    def test_missing_group(self):
        assert helpers.group_tree_parents("not-there") == []

    def test_groups(self):
        parent = factories.Group(name="parent-group")
        child = factories.Group(name="child-group")
        _make_child(child, parent)
        parents = helpers.group_tree_parents("child-group")
        assert [p["name"] for p in parents] == ["parent-group"]

    def test_does_not_query_search_index(self, tree):
        with mock.patch(
            "ckan.lib.search.query.PackageSearchQuery.run"
        ) as run:
            helpers.group_tree_parents("leaf")
        run.assert_not_called()
