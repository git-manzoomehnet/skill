window.bcCheck = async (t) => {
  await t.waitFor(() => document.cookie.includes("bc_test_user=u42"));
  t.ok(document.cookie.includes("bc_test_user=u42"), "cookie written with the resolved token");
};
