(() => {
  const toolkit = globalThis.jobHunterForm ??= {};
  const atsHosts = [
    ["Greenhouse", ["greenhouse.io"]],
    ["Lever", ["lever.co"]],
    ["Ashby", ["ashbyhq.com"]],
    ["SmartRecruiters", ["smartrecruiters.com"]],
    ["Workable", ["workable.com"]],
    ["Workday", ["myworkdayjobs.com", "myworkdaysite.com"]],
    ["Rippling", ["rippling.com"]],
  ];

  toolkit.isVisible = (element) => Boolean(
    element.getClientRects().length && getComputedStyle(element).visibility === "visible"
  );

  toolkit.challengeIsVisible = () => {
    const indicators = document.querySelectorAll(
      'iframe[src*="recaptcha/api2/anchor"], iframe[src*="recaptcha/enterprise/anchor"], ' +
      'iframe[src*="recaptcha/api2/bframe"], iframe[src*="recaptcha/enterprise/bframe"], ' +
      'iframe[src*="hcaptcha.com"], iframe[src*="challenges.cloudflare.com"], ' +
      '#captcha, #challenge-form, [data-captcha-challenge]'
    );
    return Array.from(indicators).some(toolkit.isVisible);
  };

  toolkit.atsName = () => atsHosts.find(([, domains]) => domains.some((domain) =>
    location.hostname === domain || location.hostname.endsWith("." + domain)
  ))?.[0] ?? "";

  toolkit.context = () => {
    const description = document.querySelector(
      '[itemprop="description"], [data-qa="job-description"], .job-description, ' +
      '#job-description, [class*="jobDescription"], [class*="posting-page"]'
    );
    const area = description ?? document.querySelector("article, main");
    const copy = area?.cloneNode(true);
    for (const excluded of copy?.querySelectorAll("form, script, style, nav, footer, [hidden]") ?? []) {
      excluded.remove();
    }
    for (const block of copy?.querySelectorAll("p, li, h1, h2, h3, h4, br") ?? []) block.after(" ");

    return {
      title: document.querySelector("h1")?.textContent.trim().slice(0, 200) || document.title.slice(0, 200),
      company: document.querySelector('meta[property="og:site_name"]')?.content.trim().slice(0, 200) || location.hostname,
      description: (copy?.textContent ?? "").replace(/\s+/g, " ").trim().slice(0, 12000),
      paused: toolkit.challengeIsVisible(),
    };
  };
})();
