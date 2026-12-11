window.bcCheck = async (t) => {
  const el = await t.waitFor(() => t.$("#out .demo"));
  t.ok(el, "component output inserted");
  t.eq(t.text("#out .demo"), "سلام", "component read a host setting through its owner");
};
