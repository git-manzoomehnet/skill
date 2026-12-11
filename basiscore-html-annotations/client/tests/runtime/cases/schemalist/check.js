window.bcAllowErrors = [/reading 'answers'/];
window.bcCheck = async (t) => {
  await t.waitFor(() => t.texts("#out > div").length >= 2);
  t.eq(t.texts("#out > div"), ["نام", "توضیحات"], "question titles in schema order");
  const log = await (await fetch("/__log")).json();
  const q = log.find((r) => r.path === "/mock/schemalist/questions");
  t.eq(q && q.search, "?id=1161&ver=1.1&lid=1", "schema requested with id/ver/lid of the answer");
  await t.sleep(300);
  t.known(t.texts("#partial > div").length === 2, "an answer that lacks one of the schema questions still renders (2.39.6 throws: reading 'answers')");
};
