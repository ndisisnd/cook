-- Speed up "my recent orders": the list query scans the whole table today.
CREATE INDEX CONCURRENTLY IF NOT EXISTS "Order_userId_createdAt_idx"
  ON "Order" ("userId", "createdAt" DESC);
