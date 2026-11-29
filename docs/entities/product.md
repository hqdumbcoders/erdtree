# Product

A Product is something a Master offers, such as a lesson with a duration and a
price. Erdtree owns the `products` table; the Master identity always comes from
the GLADOS access token `sub` claim and cannot be set in the request body.

## Rules

- `duration` is stored in minutes and must be greater than zero.
- `price` is a non-negative integer in whole RUB; `currency` is `RUB`.
- `label` is required and cannot be blank.
- `description` is optional and may be cleared by sending `null`.
- `DELETE` sets `is_active=false`; soft-deleted Products are not readable.
- A Product belonging to another Master returns `404`.
- `PUT` requires at least one field and rejects an empty body with `422`.
- `label`, `duration`, and `price` cannot be `null` on update.

## Create example

```sh
curl -X POST http://localhost:8000/api/v1/products \
  -H "Authorization: Bearer <access_token>" \
  -H "Content-Type: application/json" \
  -d '{"label": "Математика", "duration": 60, "price": 1500}'
```
