window.bcCheck = async (t) => {
  await t.waitFor(() => t.$$("#out li.c").length === 4);
  const roots = t.$$("#out > li.c, #out > * > li.c").filter((li) => !li.parentElement.closest("li.c"));
  t.eq(roots.map((li) => t.text(li.querySelector("span"))), ["دیجیتال", "کتاب"], "root rows");
  const digital = roots[0];
  t.eq(t.$$("li.c > span", digital).slice(1).map((s) => t.text(s)), ["موبایل", "لپ‌تاپ"], "children nested under their parent");
};
