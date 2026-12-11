window.calls = {};
function record(args) { const id = args && args.source ? args.source.id : "?"; (window.calls[id] = window.calls[id] || []).push(args.source ? args.source.rows : args); }
