const flow = new URLSearchParams(location.search).get("flow");
if (!flow || !/^[a-f0-9]{64}$/.test(flow)) {
  location.replace("/failed");
} else {
  document.querySelector("[name=flow]").value = flow;
  document.querySelector("form").hidden = false;
}
