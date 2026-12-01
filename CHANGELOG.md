# CKAN Hierarchy extension Changelog

## 1.4.0

Bug fixes:
 - `group_tree_get_longname` and `group_tree_parents` no longer call
   `organization_show`/`group_show`, which ran a facet query over the whole
   search index for every group. `group_tree_get_longname` now also finds a
   `longname` stored as a plain extra. Both return the default for an unknown
   group instead of raising.
 - `group_tree_parents` gets all parents with one query. The parent dicts no
   longer include `package_count`, `users`, `groups` or `num_followers`.

## 1.3.0

New features:
 - CKAN 2.12 support [#77](https://github.com/ckan/ckanext-hierarchy/pull/77)
 - Drop support for CKAN 2.10
 - Lazy group tree: `hierarchy/snippets/lazy_tree.html` renders only the top-level
   groups and loads the children of a group with HTMX when it's opened.
   Adds the `group_tree_level` helper and the `hierarchy.children` view.
 - Add a ruff config and type annotations

Bug fixes:
 - Pass the storage type to `h.uploads_enabled` on CKAN 2.12
 - Remove code for CKAN 2.9 and earlier

## 1.2.2

New features:
 - Test for CKAN 2.11, drop support for CKAN 2.9 [#72](https://github.com/ckan/ckanext-hierarchy/pull/72)
   + [#70](https://github.com/ckan/ckanext-hierarchy/pull/70)

Bug fixes:
 - Add missing webassets [#71](https://github.com/ckan/ckanext-hierarchy/pull/71)

## 1.2.1

New features:
 - Prepare extension for CKAN 2.10 [#61](https://github.com/ckan/ckanext-hierarchy/pull/61)
Bug Fixes:
 - Avoid using custom _show_ functions for custom group types.
   We always use `organization_show` and `group_show` functions now.
   [#64](https://github.com/ckan/ckanext-hierarchy/pull/64).
 - Several fixes for custom group types

## 1.2.0

New features:
 - Add sub groups [#55](https://github.com/ckan/ckanext-hierarchy/pull/55)
 - Frontend and templates improvements.
