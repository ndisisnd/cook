import type { FastifyPluginAsync } from "fastify";
import { z } from "zod";

const Body = z.object({ sku: z.string(), qty: z.number().int().positive() });

export const ordersRoute: FastifyPluginAsync = async (app) => {
  app.post("/", async (req, reply) => {
    const parsed = Body.safeParse(req.body);
    if (!parsed.success) return reply.code(400).send({ error: "invalid_body" });
    return reply.code(201).send({ id: crypto.randomUUID(), ...parsed.data });
  });
};
