import { defineConfig } from 'vite';
export default defineConfig({server:{proxy:{'/api':process.env.SDSS_JOURNEY_PORTS==='1'?'http://127.0.0.1:8002':'http://127.0.0.1:8000'}}});
