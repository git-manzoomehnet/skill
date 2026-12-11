window.bcCheck = async (t) => {
  // A source that already exists in host.sources when the page starts does not run the handler;
  // only publications after start do.
  t.eq(window.calls["demo.cart"], undefined, "not called for the start-up host source");
  $bc.setSource("demo.cart", [{ id: 2 }]);
  await t.waitFor(() => window.calls["demo.cart"]);
  t.eq(window.calls["demo.cart"][0], [{ id: 2 }], "handler receives args.source.rows");
  $bc.setSource("demo.cart", [{ id: 3 }]);
  await t.waitFor(() => window.calls["demo.cart"].length === 2);
  t.eq(window.calls["demo.cart"][1], [{ id: 3 }], "called once per publication");
};
