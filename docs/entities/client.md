# Client

A Client is an account created in Glados that a Master adds to their own list.
Erdtree stores only the relationship: the Master identity comes from the GLADOS
access token `sub` claim, and the Client identity is the account's Glados
`external_id`. Erdtree does not copy profile data.

## Rules

- A Client must exist in Glados before the relationship is stored.
- Adding an existing Master–Client pair again returns the existing relationship
  and does not create a duplicate while the account stays `ACTIVE`.
- One Client can be linked to several Masters; each Master sees only their own
  list.
- An unknown Client returns `404`; an unavailable or inconsistent Glados
  response returns `503`. In both cases no relationship is stored.
- A Client whose Glados status is not `ACTIVE` (blocked or deleted) is treated as
  unknown and returns `404`; Erdtree checks the `status` field on every add. The
  list endpoint does not call Glados, so a relationship stays visible if the
  account is blocked or deleted later.
- Every add verifies Glados first, so a retry during an outage returns `503`
  even when the relationship already exists.
- `POST` returns `201` for a new relationship and `200` for an existing one.
- The list endpoint returns every relationship of the Master in creation order.
  Pagination is not implemented yet.

## Add example

`client_id` must be the `external_id` of an `ACTIVE` Glados account.

```sh
curl -X POST http://localhost:8000/api/v1/clients \
  -H "Authorization: Bearer <access_token>" \
  -H "Content-Type: application/json" \
  -d '{"client_id": "0d9f0e1a-5d0e-4b9e-9a6f-5d7c8a1b2c3d"}'
```

## List example

```sh
curl http://localhost:8000/api/v1/clients \
  -H "Authorization: Bearer <access_token>"
```

The Postman requests for the add, unknown-account, and list cases are in
[`docs/postman/erdtree-client-api.postman_collection.json`](../postman/erdtree-client-api.postman_collection.json).
Fill in `access_token` (a Master token) and `client_id` (an `ACTIVE` Glados
account) before sending the first request; the collection ships them empty, so an
unfilled run fails with `401` or `422`. Run the add request twice to verify the
repeat case returns `200` without a second relationship.

## Known limitation

There is no invitation or consent step: a Master can link any `ACTIVE` Glados
account whose `external_id` they know. Accepting that behaviour is a product
decision; adding consent would change the flow.
