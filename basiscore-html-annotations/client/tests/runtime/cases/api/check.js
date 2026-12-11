window.bcCheck = async (t) => {
  await t.waitFor(() => t.$$("#raw i").length === 2);
  t.eq(t.texts("#raw i"), ["الف", "ب"], "plain JSON array published under name");
  await t.waitFor(() => t.$$("#env b").length === 1);
  t.eq(t.texts("#env b"), ["پست"], "envelope entry published under options.tableName");
};
