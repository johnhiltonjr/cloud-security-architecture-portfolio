# Architecture defense

At the end of a sprint I present the design and answer challenge questions, as I would to an architecture review board.

## Format

| Part | Time | Content |
|---|---|---|
| Context | 2 min | Business problem, scope, constraints (cost ceiling, subscription, no egress) |
| Design | 3 min | Topology, traffic matrix, private connectivity and DNS, management path, IaC ownership |
| Evidence | 2 min | What was validated, in the four-column model; what is only configured |
| Challenge | 3+ min | Board questions on isolation, identity and rights actually used, cost, failure modes, residual risk, what I would change at enterprise scale |

## Pass criteria

- Every claim is backed by evidence, or explicitly labelled as not demonstrated.
- Trade-offs are explained with the alternatives that were rejected.
- Residual risks are named with an owner.
- "I don't know" is followed by how I would find out.

## Published outcomes

| Date | Sprint | Outcome | Record |
|---|---|---|---|
| Dec 26, 2026 (planned) | ECDW Sprint 1 | — | — |
