(() => {
  const toolkit = globalThis.jobHunterForm;
  const controls = 'input:not([type]), input[type="text"], input[type="email"], input[type="tel"], ' +
    'input[type="url"], input[type="number"], input[type="file"], input[type="checkbox"], ' +
    'input[type="radio"], textarea, select, [role="combobox"]';

  const autofillNames = {
    "given-name": "firstName", "family-name": "lastName", name: "fullName",
    email: "email", tel: "phone", "address-level2": "city", "address-level1": "state",
    "country-name": "country", "country": "country", "postal-code": "postalCode",
    "organization-title": "currentTitle", organization: "currentCompany", url: "website",
  };

  const labels = new Map([
    ["firstname", "firstName"], ["givenname", "firstName"], ["lastname", "lastName"],
    ["familyname", "lastName"], ["surname", "lastName"], ["fullname", "fullName"],
    ["name", "fullName"], ["legalname", "fullName"], ["candidatefullname", "fullName"],
    ["email", "email"], ["emailaddress", "email"], ["phone", "phone"],
    ["phonenumber", "phone"], ["telephone", "phone"], ["mobile", "phone"],
    ["mobilenumber", "phone"], ["city", "city"], ["state", "state"], ["province", "state"],
    ["region", "state"], ["country", "country"], ["location", "location"],
    ["currentlocation", "location"], ["countryofresidence", "country"],
    ["zip", "postalCode"], ["zipcode", "postalCode"], ["postalcode", "postalCode"],
    ["company", "currentCompany"], ["currentcompany", "currentCompany"],
    ["employer", "currentCompany"], ["currentemployer", "currentCompany"],
    ["currenttitle", "currentTitle"], ["currentjobtitle", "currentTitle"],
    ["linkedin", "linkedin"], ["linkedinurl", "linkedin"], ["linkedinprofile", "linkedin"],
    ["linkedinprofileurl", "linkedin"], ["github", "github"], ["githuburl", "github"],
    ["githubprofile", "github"], ["githubprofileurl", "github"], ["website", "website"],
    ["personalwebsite", "website"], ["portfolio", "website"], ["portfoliourl", "website"],
  ]);

  const normalize = (value) => String(value || "").toLowerCase().replace(/[^a-z0-9]/g, "");

  const namedBy = (control) => (control.getAttribute("aria-labelledby") || "").split(/\s+/)
    .map((id) => document.getElementById(id)?.textContent.trim()).filter(Boolean).join(" ");

  function fieldLabel(control) {
    const label = control.labels?.[0]?.textContent.trim() || namedBy(control) ||
      control.getAttribute("aria-label") || control.getAttribute("placeholder");
    return label || control.closest(
      ".application-question, .ashby-application-form-field-entry, .form-group"
    )?.querySelector("legend, label, [class*='question-title']")?.textContent.trim() || "";
  }

  function profileKey(control, label) {
    const aliases = [label, control.name, control.getAttribute("data-qa")];
    const explicit = aliases.map(normalize).map((value) => labels.get(value)).find(Boolean);
    return explicit || (control.getAttribute("autocomplete") || "").split(/\s+/)
      .map((token) => Object.hasOwn(autofillNames, token) ? autofillNames[token] : "")
      .find(Boolean);
  }

  toolkit.isFilled = (control) => {
    if (control.type === "file") return Boolean(control.files?.length);
    if (control.type === "radio" || control.type === "checkbox") return control.checked;
    if (control instanceof HTMLSelectElement) {
      const option = control.selectedOptions[0];
      const placeholder = /^(?:please )?(?:choose|select)(?:\W|$)/i;
      return Boolean(option?.value && !(option.index === 0 && placeholder.test(option.text.trim())));
    }
    return Boolean(control.value?.trim());
  };

  function fieldsWithin(root) {
    return Array.from(root.querySelectorAll(controls)).flatMap((control) => {
      const file = control.type === "file";
      const label = fieldLabel(control);
      const qualifiedResume = /(?:^|[^\p{L}])(?:r[eé]sum[eé]|cv)(?:$|[^\p{L}])/iu.test(label) ||
        /^(?:candidate)?(?:resume|cv)(?:file|upload|attachment)?$/.test(normalize(control.name));
      const visibleFile = file && qualifiedResume && Array.from(control.labels || []).some(toolkit.isVisible);
      if ((!toolkit.isVisible(control) && !visibleFile) || control.matches(":disabled, [readonly], [aria-disabled=true]")) {
        return [];
      }
      const nativeChoice = control.type === "checkbox" || control.type === "radio";
      return [{
        control,
        label: (label || control.name || control.id || "Unlabeled field").slice(0, 160),
        required: Boolean(control.required || control.getAttribute("aria-required") === "true"),
        resume: file && qualifiedResume,
        key: file || nativeChoice ? undefined : profileKey(control, label),
        filled: toolkit.isFilled(control),
      }];
    });
  }

  toolkit.fields = () => {
    const forms = Array.from(document.querySelectorAll("form"));
    const candidates = forms.map(fieldsWithin);
    for (const root of document.querySelectorAll('[role="form"], .ashby-application-form')) {
      if (!root.matches("form") && !root.querySelector("form")) candidates.push(fieldsWithin(root));
    }
    const scored = candidates.map((fields) => ({
      fields,
      score: fields.filter((field) => field.key).length + 3 * fields.filter((field) => field.resume).length,
    }));
    return scored.sort((a, b) => b.score - a.score).find(({ score }) => score >= 2)?.fields ?? [];
  };
})();
