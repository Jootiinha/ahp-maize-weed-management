export async function api(path, body, multipart = false) {
  const options =
    body === undefined
      ? {}
      : { method: "POST", headers: { "X-AHP-Client": "web" } };
  if (body !== undefined) {
    if (multipart) options.body = body;
    else {
      options.headers["Content-Type"] = "application/json";
      options.body = JSON.stringify(body);
    }
  }
  const response = await fetch(`/api/${path}`, options);
  const data = await response.json();
  if (!response.ok) {
    const error = new Error(data.error || `Falha HTTP ${response.status}`);
    error.status = response.status;
    throw error;
  }
  return data;
}
