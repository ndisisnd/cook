import Fastify from "fastify";
import { ordersRoute } from "./routes/orders.js";

const app = Fastify({ logger: true });
app.register(ordersRoute, { prefix: "/orders" });

const port = Number(process.env.PORT ?? 3000);
app.listen({ port, host: "0.0.0.0" });
