// Netlify serverless proxy for OddsRelay. The secret stays server-side.
exports.handler = async (event) => {
  if (event.httpMethod !== "GET") return { statusCode: 405, body: JSON.stringify({ error: "Method not allowed" }) };
  const key = process.env.ODDSRELAY_KEY;
  if (!key) return { statusCode: 503, headers: { "Content-Type": "application/json" }, body: JSON.stringify({ error: "ODDSRELAY_KEY is not configured in Netlify environment variables." }) };
  const action = event.queryStringParameters?.action || "quote";
  if (!["quote", "fetch"].includes(action)) return { statusCode: 400, body: JSON.stringify({ error: "action must be quote or fetch" }) };
  const params = new URLSearchParams({ region: "ug", sports: "soccer", markets: "h2h" });
  if (action === "quote") params.set("quote", "true");
  const url = "https://api.oddsrelay.io/v2/odds/raw?" + params.toString();
  try {
    const response = await fetch(url, {
      method: "GET",
      headers: { "Authorization": "Bearer " + key, "Accept": "application/json", "Accept-Encoding": "gzip" }
    });
    const body = await response.text();
    return {
      statusCode: response.status,
      headers: { "Content-Type": "application/json", "Cache-Control": "no-store" },
      body: body || JSON.stringify({ status: response.status, message: response.statusText }),
    };
  } catch (error) {
    return { statusCode: 502, headers: { "Content-Type": "application/json" }, body: JSON.stringify({ error: "Could not reach OddsRelay.", detail: error.message }) };
  }
};
