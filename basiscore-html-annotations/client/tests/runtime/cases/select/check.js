window.bcCheck = async (t) => {
  const s = t.$("#s"); s.value = "published"; t.fire(s, "change");
  await t.waitFor(() => window.calls["app.status"]);
  const rows = window.calls["app.status"].pop();
  t.ok(JSON.stringify(rows).includes("published"), "published value: " + JSON.stringify(rows));
};
