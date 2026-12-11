window.bcCheck = async (t) => {
  await t.waitFor(() => t.$$("#p i").length === 2);
  t.eq(t.texts("#p i"), ["گوشی", "تبلت"], "first result -> first member (shop.products)");
  t.eq(t.texts("#c b"), ["الکترونیک"], "second result -> second member (shop.cats)");
  const log = await (await fetch("/__log")).json();
  const req = log.find((r) => r.path === "/mock/dbsource/shop.json");
  t.ok(req, "request sent to the connection url");
  t.eq(req && req.method, "POST", "verb from the connection");
  const body = new URLSearchParams(req ? req.body : "");
  t.ok((body.get("command") || "").includes("dbsource"), "command markup sent in the body");
  t.eq(body.get("dmnid"), "1001", "dmnid from default.dmnid");
};
