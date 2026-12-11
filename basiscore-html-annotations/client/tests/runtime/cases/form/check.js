window.bcCheck = async (t) => {
  await t.sleep(200);
  t.$("#f").requestSubmit();
  await t.waitFor(() => window.calls["cms.form"]);
  const row = (window.calls["cms.form"][0] || [])[0] || {};
  t.eq([row.fname, row.lname], ["علی", "رضایی"], "fields published: " + JSON.stringify(row));
  t.ok(location.search === "", "default browser submit prevented");
};
