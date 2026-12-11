window.bcCheck = async (t) => {
  await t.waitFor(() => t.$$("#out [data-bc-question-title]").length === 2);
  t.eq(t.texts("#out [data-bc-question-title]").map((s) => s.replace(/\s*\*$/, "")), ["نام", "توضیحات"], "one question per schema entry");
  const input = t.$("#out input[type=text], #out input:not([type])");
  t.ok(input, "text part rendered as an input");
  input.value = "تست"; t.fire(input, "input"); t.fire(input, "change");
  t.$("#save").click();
  await t.waitFor(() => window.calls["demo.answer"]);
  t.ok(JSON.stringify(window.calls["demo.answer"]).includes("تست"), "answer published to resultSourceId");
};
