// The file preview icon is loaded from basispanel.ir by the runtime itself; offline runs cannot reach it.
window.bcAllowErrors = [/basispanel\.ir\/asset\/component\/filemanager\/images\//];
window.bcCheck = async (t) => {
  await t.waitFor(() => t.$$("#out [data-bc-question-title]").length === 2);
  const input = t.$("#out input[type=text], #out input:not([type])");
  input.value = "سند"; t.fire(input, "input"); t.fire(input, "change");
  const file = t.$("#out input[type=file]");
  t.ok(file, "upload part rendered as a file input");
  const dt = new DataTransfer(); dt.items.add(new File(["hello"], "readme.txt", { type: "text/plain" }));
  file.files = dt.files; t.fire(file, "change");
  await t.sleep(200);
  t.$("#save").click();
  await t.waitFor(() => window.calls["uploader.uploading"]);
  const log = await (await fetch("/__log")).json();
  const post = log.find((r) => r.path === "/mock/schemauploader/answer-json.json");
  t.eq(post && post.method, "POST", "answer JSON posted to url");
  t.ok(JSON.stringify(window.calls["uploader.uploading"]).includes("successful"), "<name>.uploading carries the server reply");
  await t.waitFor(() => window.calls["uploader.uploaded"]);
  const log2 = await (await fetch("/__log")).json();
  t.ok(log2.some((r) => r.path === "/mock/schemauploader/blob.json" && r.method === "POST"), "each blob file posted to the blob url");
  t.ok(JSON.stringify(window.calls["uploader.uploaded"]).includes("uploadFileResult"), "<name>.uploaded published after the blob uploads");
};
