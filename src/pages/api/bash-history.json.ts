// Static JSON endpoint: https://sparshraj.me/api/bash-history.json
// The same sanitized data the /bash-history page is built from (see scripts/export-bash-history.py).
import data from "../../data/bash-history.json";

export const GET = () =>
  new Response(JSON.stringify(data, null, 1), {
    headers: { "Content-Type": "application/json; charset=utf-8" },
  });
