const button = document.getElementById("copy");
const shortLink = document.getElementById("short-link");

if (button && navigator.clipboard) {
  button.hidden = false;
  button.addEventListener("click", async () => {
    await navigator.clipboard.writeText(shortLink.value);
    button.textContent = "Copied";
  });
}
