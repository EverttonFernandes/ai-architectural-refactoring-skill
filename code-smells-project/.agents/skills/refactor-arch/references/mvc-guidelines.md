# Technology-neutral MVC responsibilities

A route/view owns transport, parsing, and representation (including JSON). Its controller
coordinates a use case. Domain/data models own invariants and persistence contracts, not
HTTP. Optional services own shared or complex business operations where warranted. The
composition root registers routes, initializes config and assembles dependencies. Use
native middleware for cross-cutting concerns and a shared error boundary. Dependency flow
is route → controller → optional service → model/data. Use functions/modules when natural.

Propose moves by responsibility and testability, not directory names. Retain suitable
layers in partly structured code. Preserve method/path, status, response structure, side
effects, legitimate access, startup and integration contracts except for explicitly
approved deltas. A misleading public key is still a contract; prefer clearer internal names
and an unchanged mapped key. Avoid framework replacement, empty layers and needless DI
containers.
