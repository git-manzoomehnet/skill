window.bcCheck = async (t) => {
  const svg = await t.waitFor(() => t.$("#out svg"));
  t.ok(svg, "an <svg> is drawn");
  await t.waitFor(() => t.$$("#out svg path.bar").length === 3);
  t.eq(t.$$("#out svg path.bar").map((p) => p.getAttribute("title")), ["فروردین", "اردیبهشت", "خرداد"], "one bar per row, titled by the group column");
  t.ok(t.text("#out").includes("فروش"), "chart title");
};
