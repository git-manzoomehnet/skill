class DemoComponent {
  constructor(owner) { this.owner = owner; }
  async initializeAsync() {}
  async runAsync() {
    const s = this.owner.getSetting("demo-component", null) || { label: "?" };
    this.owner.setContent(this.owner.toNode('<div class="demo">' + s.label + '</div>'));
  }
}
