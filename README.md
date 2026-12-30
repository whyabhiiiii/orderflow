# OrderFlow

Track a restaurant order from checkout to delivery across three dashboards. The restaurant updates preparation status, the driver takes over at pickup, and the customer can follow the order without refreshing.

[Order API](backend/app/api/orders.py) · [WebSocket handler](backend/app/websockets/tracker.py) · [React dashboards](frontend/src/pages/)

## Quick Start

This demo runs on your computer. Use sample addresses and skip **Update Location**. The demo sockets do not verify viewer identity. Install Docker with Compose v2, then run these commands.

```sh
git clone https://github.com/whyabhiiiii/orderflow.git
cd orderflow
docker compose up --build -d
docker compose ps
```

Wait until the [health endpoint](http://localhost:8000/api/health) reports `healthy`. Load the sample accounts and restaurant menus once.

```sh
docker compose exec backend python -m scripts.seed
```

Open the [web app](http://localhost:5173) in separate browser profiles for each role. The seed script prints the local demo logins. Separate profiles keep each role’s saved session independent.

## Follow one order

| Role | Action | What to check |
| --- | --- | --- |
| Customer | Open Tandoori Nights, add a dish and place an order with a sample address. | The order starts at **Placed**. |
| Restaurant | Use the Tandoori Nights account and reopen the orders tab. Choose **Confirm**, **Start Preparing** and **Mark Ready**. | The customer sees the status change and the driver can find the ready order. |
| Driver | Refresh **Available**, choose **Pick Up**, then open **My Deliveries** and select **On the Way** and **Delivered**. | The order moves into delivery history. |

Open the [FastAPI docs](http://localhost:8000/docs) to inspect the requests. Run `docker compose down` to stop the demo while keeping the database volume.

## How updates reach the customer

The React client opens a WebSocket at `/ws/orders/{order_id}`. FastAPI handles order changes, PostgreSQL stores order state, and Redis Pub/Sub carries status and location updates to connected clients. Celery handles background work.

## API Endpoints

### Auth
- `POST /api/auth/register` — Create account (customer, restaurant, or driver)
- `POST /api/auth/login` — Get JWT token
- `GET /api/auth/me` — Current user profile

### Restaurants
- `GET /api/restaurants` — List restaurants (paginated)
- `GET /api/restaurants/{id}` — Restaurant details
- `GET /api/restaurants/{id}/menu` — Restaurant menu
- `POST /api/restaurants/menu` — Add menu item (restaurant only)
- `PATCH /api/restaurants/menu/{id}` — Update menu item
- `DELETE /api/restaurants/menu/{id}` — Remove menu item

### Orders
- `POST /api/orders` — Place order (customer only)
- `GET /api/orders` — List your orders (filtered by role)
- `GET /api/orders/{id}` — Order details
- `PATCH /api/orders/{id}/status` — Update order status
- `POST /api/orders/{id}/assign` — Driver picks up order
- `POST /api/orders/driver/location` — Update driver GPS

### WebSocket
- `ws://localhost:8000/ws/orders/{order_id}` — Real-time order tracking

## Local development

The frontend container connects to the backend through the Compose service name `backend`. When Vite runs outside Docker it defaults to localhost. The published ports are bound to the local machine. Before considering a public deployment, add per-order WebSocket authorisation and review credentials and location privacy.

## Project Structure

```
orderflow/
├── backend/
│   ├── app/
│   │   ├── api/          # Route handlers
│   │   ├── core/         # Config, DB, auth, Redis
│   │   ├── models/       # SQLAlchemy models
│   │   ├── schemas/      # Pydantic schemas
│   │   └── websockets/   # WebSocket manager
│   ├── workers/          # Celery tasks
│   └── migrations/       # Alembic
├── frontend/
│   └── src/
│       ├── components/   # Reusable UI
│       ├── contexts/     # Auth state
│       ├── hooks/        # WebSocket hook
│       ├── pages/        # Role dashboards
│       └── services/     # API client
└── docker-compose.yml
```
