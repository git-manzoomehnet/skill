window.bcCheck = async (t) => {
  await t.waitFor(() => t.$$("#out .n").length === 2);
  t.eq(t.texts("#out .n"), ["خبر یک", "خبر دو"], "rows rendered in order");
  t.eq(t.$$("#out basis").length, 0, "<basis> replaced");
  $bc.setSource("demo.news", [{ id: 3, title: "خبر سه" }]);
  await t.waitFor(() => t.texts("#out .n").join() === "خبر سه");
  t.eq(t.texts("#out .n"), ["خبر سه"], "re-render on setSource");
};
