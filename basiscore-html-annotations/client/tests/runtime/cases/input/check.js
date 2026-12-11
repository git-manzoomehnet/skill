window.bcCheck = async (t) => {
  const q = t.$("#q"); q.value = "کتاب"; t.fire(q, "keyup");
  await t.waitFor(() => window.calls["app.query"]);
  t.eq(window.calls["app.query"][0], [{ value: "کتاب" }], "source app.query = [{ value }]");
  await t.waitFor(() => t.text("#echo") === "کتاب");
  t.eq(t.text("#echo"), "کتاب", "token [##app.query.value##] updates");
};
