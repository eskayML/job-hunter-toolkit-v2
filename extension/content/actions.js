(() => {
  const toolkit = globalThis.jobHunterForm;

  function assignValue(control, answer) {
    if (!control.isConnected || control.matches(":disabled, [readonly], [aria-disabled=true]")) return false;
    if (control.matches('[role="combobox"], [aria-autocomplete]')) return false;
    const prototype = control instanceof HTMLSelectElement ? HTMLSelectElement.prototype :
      control instanceof HTMLTextAreaElement ? HTMLTextAreaElement.prototype : HTMLInputElement.prototype;
    if (control instanceof HTMLSelectElement) {
      if (control.multiple) return false;
      const normalized = answer.trim().toLowerCase();
      const option = Array.from(control.options).find((candidate) => (
        candidate.value && !candidate.disabled && !candidate.closest("optgroup[disabled]") &&
        [candidate.value, candidate.text].some((text) => text.trim().toLowerCase() === normalized)
      ));
      if (!option) return false;
      answer = option.value;
    }
    const setValue = Object.getOwnPropertyDescriptor(prototype, "value")?.set;
    if (!setValue) return false;
    setValue.call(control, answer);
    if (control.value !== answer) return false;
    control.dispatchEvent(new Event("input", { bubbles: true, composed: true }));
    control.dispatchEvent(new Event("change", { bubbles: true }));
    return true;
  }

  toolkit.act = (action, profile, attachment) => {
    let paused = toolkit.challengeIsVisible();
    if (paused) return { paused };
    const fields = toolkit.fields();
    let changed = 0;
    if (action === "fill") {
      const fullName = [profile.firstName, profile.lastName].filter(Boolean).join(" ");
      const data = { ...profile, fullName };
      for (const field of fields) {
        if (toolkit.challengeIsVisible()) {
          paused = true;
          break;
        }
        const answer = field.key && data[field.key];
        if (!field.filled && !toolkit.isFilled(field.control) && answer && assignValue(field.control, answer)) changed += 1;
      }
    }
    if (action === "attach") {
      const targets = fields.filter((field) => field.resume && !field.filled && field.control.isConnected);
      if (targets.length !== 1) throw new Error("Identify one empty résumé upload field or attach the file manually.");
      const control = targets[0].control;
      const accepted = control.accept.toLowerCase().split(",").map((type) => type.trim()).filter(Boolean);
      if (accepted.length && !accepted.some((type) => [".pdf", "application/pdf", "application/*", "*/*"].includes(type))) {
        throw new Error("The identified résumé field does not accept a PDF.");
      }
      const bytes = Uint8Array.from(atob(attachment.base64), (character) => character.charCodeAt(0));
      const file = new File([bytes], attachment.filename, { type: "application/pdf" });
      const transfer = new DataTransfer();
      transfer.items.add(file);
      control.files = transfer.files;
      control.dispatchEvent(new Event("input", { bubbles: true, composed: true }));
      control.dispatchEvent(new Event("change", { bubbles: true }));
      changed = 1;
    }
    const current = action === "scan" ? fields : toolkit.fields();
    return {
      paused,
      ats: toolkit.atsName(),
      changed,
      fields: current.length,
      remaining: current.filter((field) => field.required && !field.filled).map((field) => field.label),
    };
  };
})();
