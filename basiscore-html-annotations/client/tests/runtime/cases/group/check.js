window.bcCheck = async (t) => {
  await t.waitFor(() => t.$$("#out span.i").length === 2);
  t.eq(t.texts("#out span.i"), ["الف", "ب"], "children use the group's own sources");
  await t.waitFor(() => t.text("#outer") === "بیرون");
  t.eq(t.text("#outer"), "بیرون", "page tokens outside the group still work");
};
