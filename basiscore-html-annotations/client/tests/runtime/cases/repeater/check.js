window.bcCheck = async (t) => {
  await t.waitFor(() => t.texts("#out li.u").join("|") === "1-علی|2-سارا");
  t.eq(t.texts("#out li.u"), ["1-علی", "2-سارا"], "inner markup repeated with row tokens");
};
