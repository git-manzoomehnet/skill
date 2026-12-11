window.bcCheck = async (t) => {
  await t.waitFor(() => t.$$("#join i").length === 3);
  t.eq(t.texts("#join i"), ["علی:18", "علی:20", "سارا:-"], "left join rows, columns prefixed with source names");
  await t.waitFor(() => t.$$("#sql b").length === 2);
  t.eq(t.texts("#sql b")[0], "علی=38", "sql member with sort");
};
