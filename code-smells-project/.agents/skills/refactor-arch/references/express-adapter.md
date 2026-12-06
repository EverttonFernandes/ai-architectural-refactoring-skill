# Express details

Trace `app.use`, router mounts, middleware order, methods and error middleware. Confirm
the Express major version before relying on promise rejection semantics. Preserve
registered paths and route order. Use Router and explicit composition; keep transport
handlers thin and attach error middleware after routes. Compare input parsing, async error
propagation, and response headers/status. Review package scripts before running them.
Boot HTTP and use the existing HTTP test approach with isolated ports and data.
