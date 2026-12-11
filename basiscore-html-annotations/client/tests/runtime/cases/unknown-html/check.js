window.bcCheck = async (t) => {
  await t.sleep(200);
  t.$("#b").click();
  await t.waitFor(() => window.calls["app.action"]);
  t.ok(JSON.stringify(window.calls["app.action"][0]).includes("reload"), "bc-value published: " + JSON.stringify(window.calls["app.action"][0]));
};
