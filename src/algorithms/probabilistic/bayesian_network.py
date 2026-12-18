"""Discrete Bayesian Network with exact inference by enumeration."""

from __future__ import annotations

import math
from collections import deque
from collections.abc import Mapping, Sequence
from typing import Any


class BayesianNetwork:
    """Discrete Directed Acyclic Graph (DAG) with Conditional Probability Tables.

    Inputs:
        nodes: Mapping ``node -> {"domain": [...], "parents": [...], "cpt": {...}}``.
            For root nodes (no parents), ``cpt`` maps ``() -> {val: prob}`` or
            directly ``{val: prob}``. For child nodes, ``cpt`` maps parent-value
            tuples ``(v1, ...) -> {val: prob}``.

    Assumptions:
        Graph must be a finite DAG and every CPT row must be non-negative and
        sum to 1.0 within floating-point tolerance.

    Complexity:
        Exact enumeration runs in O(d^N) worst case over N variables of domain
        size d; suitable for small-to-medium interpretable graphical models.

    Limitations:
        Exact enumeration does not scale to large networks (hundreds of nodes),
        where variable elimination or MCMC sampling would be required.
    """

    def __init__(self, nodes: Mapping[str, Mapping[str, Any]]) -> None:
        if not nodes:
            raise ValueError("Bayesian network must contain at least one node.")

        self.domains: dict[str, list[Any]] = {}
        self.parents: dict[str, list[str]] = {}
        self.cpts: dict[str, dict[tuple[Any, ...], dict[Any, float]]] = {}

        for name, spec in nodes.items():
            domain = list(spec["domain"])
            if not domain:
                raise ValueError(f"Node {name!r} must have a non-empty domain.")
            parents = list(spec.get("parents", []))
            self.domains[name] = domain
            self.parents[name] = parents

            raw_cpt = spec["cpt"]
            normalized_cpt: dict[tuple[Any, ...], dict[Any, float]] = {}
            if not parents:
                row = raw_cpt.get((), raw_cpt)
                normalized_cpt[()] = self._validate_row(name, (), domain, row)
            else:
                for key, row in raw_cpt.items():
                    key_tuple = key if isinstance(key, tuple) else (key,)
                    if len(key_tuple) != len(parents):
                        raise ValueError(
                            f"Node {name!r} CPT key {key!r} length does not match parents {parents}"
                        )
                    normalized_cpt[key_tuple] = self._validate_row(
                        name, key_tuple, domain, row
                    )
            self.cpts[name] = normalized_cpt

        for name, parents in self.parents.items():
            for parent in parents:
                if parent not in self.domains:
                    raise ValueError(f"Node {name!r} references unknown parent {parent!r}")

        self.topo_order = self._topological_sort()

    @staticmethod
    def _validate_row(
        node_name: str,
        parent_key: tuple[Any, ...],
        domain: Sequence[Any],
        row: Mapping[Any, float],
    ) -> dict[Any, float]:
        if set(row.keys()) != set(domain):
            raise ValueError(
                f"CPT row for {node_name!r} (parents={parent_key}) must cover domain {domain}"
            )
        cleaned: dict[Any, float] = {}
        total = 0.0
        for val in domain:
            prob = float(row[val])
            if not math.isfinite(prob) or prob < 0.0 or prob > 1.0:
                raise ValueError(
                    f"Invalid probability {prob} in CPT of {node_name!r}"
                )
            cleaned[val] = prob
            total += prob
        if not math.isclose(total, 1.0, rel_tol=1e-9, abs_tol=1e-9):
            raise ValueError(
                f"CPT row for {node_name!r} (parents={parent_key}) sums to {total}, expected 1.0"
            )
        return cleaned

    def _topological_sort(self) -> list[str]:
        in_degree = {n: len(self.parents[n]) for n in self.domains}
        children: dict[str, list[str]] = {n: [] for n in self.domains}
        for node, parents in self.parents.items():
            for p in parents:
                children[p].append(node)

        queue: deque[str] = deque(n for n, deg in in_degree.items() if deg == 0)
        order: list[str] = []
        while queue:
            curr = queue.popleft()
            order.append(curr)
            for child in children[curr]:
                in_degree[child] -= 1
                if in_degree[child] == 0:
                    queue.append(child)

        if len(order) != len(self.domains):
            raise ValueError("Bayesian network graph must be acyclic (contains a cycle).")
        return order

    def prob(self, node: str, value: Any, parent_values: tuple[Any, ...]) -> float:
        """Look up P(node = value | parents = parent_values)."""
        return self.cpts[node][parent_values][value]


def infer_posterior(
    network: BayesianNetwork,
    query_var: str,
    evidence: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """Compute exact posterior P(query_var | evidence) via enumeration."""
    if query_var not in network.domains:
        raise ValueError(f"Unknown query variable: {query_var!r}")

    ev = dict(evidence or {})
    for var, val in ev.items():
        if var not in network.domains:
            raise ValueError(f"Unknown evidence variable: {var!r}")
        if val not in network.domains[var]:
            raise ValueError(f"Invalid value {val!r} for evidence variable {var!r}")

    def _enumerate_all(variables: list[str], assignment: dict[str, Any]) -> float:
        if not variables:
            return 1.0
        first, rest = variables[0], variables[1:]
        parent_vals = tuple(assignment[p] for p in network.parents[first])
        if first in assignment:
            return network.prob(first, assignment[first], parent_vals) * _enumerate_all(
                rest, assignment
            )
        total = 0.0
        for val in network.domains[first]:
            next_assign = dict(assignment)
            next_assign[first] = val
            total += network.prob(first, val, parent_vals) * _enumerate_all(
                rest, next_assign
            )
        return total

    unnormalized: dict[Any, float] = {}
    for q_val in network.domains[query_var]:
        if query_var in ev:
            unnormalized[q_val] = (
                _enumerate_all(network.topo_order, dict(ev))
                if ev[query_var] == q_val
                else 0.0
            )
        else:
            unnormalized[q_val] = _enumerate_all(
                network.topo_order, {**ev, query_var: q_val}
            )

    norm_const = sum(unnormalized.values())
    if norm_const <= 0.0:
        raise ValueError("Evidence has zero probability under the Bayesian network.")

    distribution = {val: weight / norm_const for val, weight in unnormalized.items()}
    return {
        "query": query_var,
        "evidence": ev,
        "distribution": distribution,
        "normalization_constant": norm_const,
    }


def build_alarm_network() -> BayesianNetwork:
    """Construct the classic Russell & Norvig Burglary-Alarm Bayesian network."""
    return BayesianNetwork(
        {
            "Burglary": {
                "domain": [True, False],
                "parents": [],
                "cpt": {True: 0.001, False: 0.999},
            },
            "Earthquake": {
                "domain": [True, False],
                "parents": [],
                "cpt": {True: 0.002, False: 0.998},
            },
            "Alarm": {
                "domain": [True, False],
                "parents": ["Burglary", "Earthquake"],
                "cpt": {
                    (True, True): {True: 0.95, False: 0.05},
                    (True, False): {True: 0.94, False: 0.06},
                    (False, True): {True: 0.29, False: 0.71},
                    (False, False): {True: 0.001, False: 0.999},
                },
            },
            "JohnCalls": {
                "domain": [True, False],
                "parents": ["Alarm"],
                "cpt": {
                    (True,): {True: 0.90, False: 0.10},
                    (False,): {True: 0.05, False: 0.95},
                },
            },
            "MaryCalls": {
                "domain": [True, False],
                "parents": ["Alarm"],
                "cpt": {
                    (True,): {True: 0.70, False: 0.30},
                    (False,): {True: 0.01, False: 0.99},
                },
            },
        }
    )
