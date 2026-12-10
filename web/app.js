const form = document.getElementById("preview-form");
const input = document.getElementById("target");
const output = document.getElementById("response-output");
const state = document.getElementById("response-state");

form.addEventListener("submit", async (event) => {
  event.preventDefault();
  const target = input.value.trim();
  if (!target) return;
  state.textContent = "REQUEST IN PROGRESS";
  output.textContent = "Contacting preview gateway…";
  try {
    const response = await fetch(`/preview?url=${encodeURIComponent(target)}`, {
      headers: { "Accept": "application/json" }
    });
    const data = await response.json();
    output.textContent = JSON.stringify(data, null, 2);
    state.textContent = `GATEWAY RESPONSE · HTTP ${response.status}`;
  } catch (error) {
    output.textContent = `Request failed: ${error.message}`;
    state.textContent = "CONNECTION ERROR";
  }
});
