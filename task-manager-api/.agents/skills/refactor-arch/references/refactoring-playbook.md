# Refactoring playbook

Each pair is synthetic, project-independent, and deliberately partial. Apply only to
approved corresponding findings after capturing the contract. Read adapter and security
details only when relevant. Preserve public names and types, legitimate effects, and
transaction/error boundaries. Phase 2 uses the strategy index in the catalog. Open a
section of this playbook only for an approved Phase 3 action.

## T01 Decompose a god module

When transport, domain and data are coupled, map startup and transaction ownership first.
Split by responsibility and assemble at startup. Test the same HTTP shape and effects
and that domain tests run without HTTP; stop if extraction changes initialization order.

```python
# Before
@app.post("/reservations")
def reserve():
    seats = int(request.json["seats"])
    return jsonify(db_insert(seats, seats * 20)), 201

# After: transport delegates to a composed controller
@app.post("/reservations")
def reserve():
    return jsonify(reservations.create(int(request.json["seats"]))), 201
# Domain and storage are composed at startup: ReservationService(rates, repository).
```

## T02 Externalize credentials

When a fixed value reaches runtime wiring, identify its actual config entry and approved
provider. Preserve environment precedence. Test missing config and valid isolated
configuration; logs must remain free of values. Owner-led rotation requires separate approval.

```js
// Before
const client = makeClient("fixture-placeholder");
// After
const key = process.env.PROVIDER_KEY;
if (!key) throw new Error("PROVIDER_KEY is required");
const client = makeClient(key);
```

## T03 Bind query values

When dynamic query construction is confirmed, identify the exact driver and parameter
style. Bind values and choose dynamic identifiers from a closed mapping. Verify correct
lookups for ordinary text, quotes and empty results. Keep transaction semantics unchanged.

```python
# Before: preassembled query contains a caller-provided value
rows = connection.execute(assembled_query).fetchall()
# After: SQLite driver binds the search term
rows = connection.execute("SELECT id FROM labels WHERE title = ?", (title,)).fetchall()
```

## T04 Enforce the existing access policy

Before tightening a protected action, identify the trusted principal and intended policy.
Apply it before accessing or modifying private data. Test owner, unrelated principal and
anonymous requests. Do not invent roles or change approved denial semantics.

```js
// Before
res.json(await documents.find(req.params.id));
// After: documents.visibleTo applies the existing owner policy
if (!req.user) return res.sendStatus(401); // Existing anonymous-user contract.
const document = await documents.visibleTo(req.user.id, req.params.id);
if (!document) return res.sendStatus(404);
return res.json(document);
```

## T05 Extract a use case

When HTTP handles multiple domain decisions, characterize each branch. Move the operations
to a cohesive use case; leave validation and representation at the boundary. Verify that
status, payload, and write behavior agree for each branch.

```js
// Before
router.post("/quotes", (req, res) => {
  res.json({ cost: req.body.quantity * rateFor(req.body.region) });
});
// After
router.post("/quotes", (req, res) => {
  res.json({ cost: quoteService.calculate(req.body.quantity, req.body.region) });
});
```

## T06 Inject at composition

When direct dependency construction prevents test substitution, identify the boundary that
needs variation. Inject the smallest native interface. Verify isolated behavior and actual
startup wiring; preserve dependency lifetime and configuration precedence.

```python
# Before
def exchange(amount):
    return RemoteRates().convert(amount)
# After
def exchange(amount, rates):
    return rates.convert(amount)
# The entry point supplies RemoteRates(); unit tests supply a deterministic implementation.
```

## T07 Scope mutable state

When request data is global with accidental lifetime, characterize whether any cross-request
effect is legitimate. Move transient state per request and use an appropriate store for
intentional sharing. Validate independent and overlapping requests.

```js
// Before: module-level shared array
const warnings = [];
app.post("/imports", handleImportUsing(warnings));
// After
app.post("/imports", (req, res) => handleImport(req, res, []));
```

## T08 Batch related reads

When reads scale with loop cardinality, identify allowed row counts, missing relationships
and ordering. Batch or join within driver limits. Compare payloads and query counts on
zero, one and many records, including missing relations.

```python
# Before
labels = [repo.find_label(row.label_id) for row in rows]
# After
by_id = repo.find_labels({row.label_id for row in rows})
labels = [by_id.get(row.label_id) for row in rows]
```

## T09 Validate at the boundary

When callers can violate downstream assumptions, distinguish parse errors and domain
invariants. Apply the approved type/range checking and preserve the error schema.
Test valid, missing, null and wrong-type inputs; keep writes behind validation.

```js
// Before
return res.json(service.capacity(req.body.amount));
// After
const { amount } = req.body ?? {};
if (!Number.isInteger(amount) || amount < 1) return res.status(400).json({ error: "Invalid amount" });
return res.json(service.capacity(amount));
```

## T10 Consolidate a shared rule

When two call sites implement the same policy, verify their boundary handling agrees.
Extract only the shared calculation. Rerun both paths and guard against accidentally
coupling different domains.

```python
# Before (in each call site)
total = price * quantity if quantity > 0 else 0
# After
def line_total(price, quantity):
    return price * quantity if quantity > 0 else 0
total = line_total(price, quantity)
```

## T11 Centralize error mapping

When error paths duplicate or leak details, enumerate the observed public mappings,
then install an error boundary with stable sanitized output. Verify known, unexpected
and async error handling with the actual framework version.

```js
// Before
try { save(); } catch (error) { res.status(500).json({ error: error.message }); }
// After: in the route
try { save(); } catch (error) { next(error); }
// Register at the application boundary after routes.
app.use((error, req, res, next) => res.status(500).json({ error: "Internal error" }));
```

## T12 Replace a deprecated call

After confirming upstream deprecation and available versions, replace the symbol
using its documented compatible equivalent. Check defaults and null/error semantics.
Treat upgrades outside the approved dependency range as separate changes. This synthetic
pair applies to SQLAlchemy 2.0, which documents `Query.get()` as legacy and provides
`Session.get()`; the latter has been available since 1.4. Check existing and missing
primary keys, identity-map behavior, and any loader options in use.
[SQLAlchemy 2.0 Query API](https://docs.sqlalchemy.org/en/20/orm/queryguide/query.html#sqlalchemy.orm.Query.get) ·
[Session.get](https://docs.sqlalchemy.org/en/20/orm/session_api.html#sqlalchemy.orm.Session.get).

```python
# Before: SQLAlchemy Query.get legacy API, when confirmed for the installed version
row = session.query(Label).get(identifier)
# After: SQLAlchemy Session.get where available
row = session.get(Label, identifier)
```

## T13 Name policy values

When a business literal lacks context, name its purpose without changing the value or
introducing arbitrary runtime configuration. Verify threshold behavior before and after.

```python
# Before
eligible = age_days >= 30
# After
MINIMUM_ACCOUNT_AGE_DAYS = 30
eligible = age_days >= MINIMUM_ACCOUNT_AGE_DAYS
```

## T14 Clarify internal names

When a name obscures meaning, identify API keys, storage names and dynamic consumers.
Rename only internal values where possible; preserve public keys, unit and types.
Compare serialized payloads and downstream contract tests.

```js
// Before
const p = record.amount;
return { paid: p };
// After
const paidAmount = record.amount;
return { paid: paidAmount };
```
