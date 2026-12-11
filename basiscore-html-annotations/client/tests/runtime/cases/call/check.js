window.bcCheck = async (t) => {
  const frag = await t.waitFor(() => t.$("#out .frag"));
  t.ok(frag, "fragment inserted");
  await t.waitFor(() => t.text("#out .frag .who") === "مهمان");
  t.eq(t.text("#out .frag .who"), "مهمان", "tokens inside the fragment are resolved");
  await t.waitFor(() => t.$$("#out .frag li").length === 1);
  t.eq(t.texts("#out .frag li"), ["مهمان"], "commands inside the fragment run");
  const log = await (await fetch("/__log")).json();
  t.ok(log.some((r) => r.path === "/mock/call/fragment.html" && r.method === "GET"), "requested <callcommand url><file> with GET");
};
