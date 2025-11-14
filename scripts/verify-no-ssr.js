/**
 * verify-no-ssr.js
 * ----------------
 * Quick diagnostic script that checks whether dashboard routes are being
 * pre-rendered (SSR) or correctly served as client-only.
 *
 * It sends requests to key dashboard endpoints and inspects the __NEXT_DATA__ payload.
 * If SSR is still active, it will log a warning with the route name.
 */

const BASE_URL = "http://localhost:3000";
const ROUTES = [
  "/dashboard",
  "/dashboard/licenses",
  "/dashboard/cme-activities",
  "/dashboard/documents/upload",
  "/dashboard/compliance",
];

(async () => {
  console.log("🔍 Checking for SSR responses under /dashboard...\n");

  for (const route of ROUTES) {
    try {
      const res = await fetch(`${BASE_URL}${route}`);
      const html = await res.text();

      const hasNextData = html.includes("__NEXT_DATA__");
      const ssrMatch = html.match(/"ssr":(true|false)/);
      const isSSR = ssrMatch ? ssrMatch[1] === "true" : null;

      if (hasNextData && isSSR === false) {
        console.log(`✅ ${route} → Client-only (SSR disabled)`);
      } else if (hasNextData && isSSR === true) {
        console.warn(`⚠️ ${route} → Still SSR rendered! Check layout inheritance.`);
      } else {
        console.log(`ℹ️ ${route} → Non-standard response (check manually)`);
      }
    } catch (err) {
      console.error(`❌ ${route} → Failed to fetch (${err.message})`);
    }
  }

  console.log("\n✅ Verification complete. All routes should show SSR disabled.\n");
})();
