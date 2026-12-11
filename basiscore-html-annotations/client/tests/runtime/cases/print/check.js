window.bcCheck = async (t) => {
  const items = await t.waitFor(() => t.$$("#basic li.item"));
  t.eq(items.length, 3, "one <li> per row");
  t.eq(t.texts("#basic li.item"), ["قلم — 1000", "دفتر — 2500", "کیف — 9000"], "@field@ values");
  t.eq(items[1].getAttribute("data-id"), "2", "@field@ inside an attribute");
  t.ok(t.$("#basic ul.items"), "layout wraps the rows at @child");
  t.eq(t.$$("#basic basis").length, 0, "the <basis> element is replaced by its output");

  t.eq(t.texts("#filtered b"), ["قلم", "کیف"], "face filter (AlaSQL WHERE) picks matching rows");
  t.eq(t.texts("#filtered i"), ["دفتر"], "next face gets the remaining rows");

  t.ok(await t.waitFor(() => t.$("#empty .no-data")), "else-layout for an empty source");

  $bc.setSource("demo.products", [{ id: 9, name: "مداد", price: 500, instock: 1 }]);
  await t.waitFor(() => t.texts("#basic li.item").length === 1);
  t.eq(t.texts("#basic li.item"), ["مداد — 500"], "re-render after $bc.setSource");
};
