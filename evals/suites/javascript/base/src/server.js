import { createApp } from './app.js';
import { openDb } from './db.js';

const port = Number(process.env.PORT ?? 3000);
createApp(openDb(process.env.DB_FILE ?? 'shop.db')).listen(port, () => console.log(`listening on ${port}`));
