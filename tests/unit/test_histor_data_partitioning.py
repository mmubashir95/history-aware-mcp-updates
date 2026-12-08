from mcp_history_security.data.histor.partitioning import Target, _allocate, _components


def _target(
    name: str,
    server: str = "s",
    cluster: str = "c",
    repository: str | None = None,
    package: str | None = None,
) -> Target:
    return Target(
        (server, name),
        server,
        name,
        "remote",
        10,
        cluster,
        True,
        repository,
        package,
        None,
        "t",
        None,
        {"warden_new": 0, "warden_modified": 0},
    )


def test_exact_identity_groups_but_unknown_does_not() -> None:
    targets = [
        _target("a", server="a", cluster="a", repository="https://github.com/x/y"),
        _target("b", server="b", cluster="b", repository="https://github.com/x/y"),
        _target("c", server="c", cluster="c"),
        _target("d", server="d", cluster="d"),
    ]
    groups = _components(targets, "g2")
    assert groups[targets[0].key] == groups[targets[1].key]
    assert groups[targets[2].key] != groups[targets[3].key]


def test_transitive_components_and_assignment_are_deterministic() -> None:
    targets = [
        _target("a", server="x", cluster="one"),
        _target("b", server="x", cluster="two"),
        _target("c", server="z", cluster="two"),
        _target("d", server="q", cluster="four"),
    ]
    groups = _components(targets, "g1")
    assert len(set(groups.values())) == 2
    ratios = {"train": 0.7, "validation": 0.15, "test": 0.15}
    assert _allocate(targets, groups, ratios) == _allocate(targets, groups, ratios)


def test_package_identity_is_an_exact_g2_link() -> None:
    targets = [
        _target("a", server="a", cluster="a", package="pkg-a"),
        _target("b", server="b", cluster="b", package="pkg-a"),
    ]
    groups = _components(targets, "g2")
    assert groups[targets[0].key] == groups[targets[1].key]


def test_component_members_cannot_be_split_by_soft_objective() -> None:
    targets = [
        _target(str(number), server="same", cluster="same") for number in range(4)
    ]
    targets.append(_target("other", server="other", cluster="other"))
    groups = _components(targets, "g1")
    assigned = _allocate(
        targets, groups, {"train": 0.6, "validation": 0.2, "test": 0.2}
    )
    assert len({assigned[target.key] for target in targets[:4]}) == 1
    assert set(assigned) == {target.key for target in targets}
