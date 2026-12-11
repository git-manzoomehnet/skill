window.bcCheck = async (t) => {
  await t.waitFor(() => t.$$("#out section.g").length === 2);
  t.eq(t.texts("#out section.g h3"), ["ارسال؟", "مرجوعی؟"], "one level-1 face per group");
  t.known(t.$$("#out p.a").length === 3, "level-2 faces render the rows of each group (broken in client 2.39.6)");
};
