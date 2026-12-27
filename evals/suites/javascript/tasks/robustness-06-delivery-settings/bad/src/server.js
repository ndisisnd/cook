import { createApp } from './app.js';
import { openDb } from './db.js';
import { loadSettings } from './settings.js';

const port = Number(process.env.PORT ?? 3000);
createApp(openDb(process.env.DB_FILE ?? 'shop.db'), loadSettings(process.env)).listen(port, () => console.log(`listening on ${port}`));
