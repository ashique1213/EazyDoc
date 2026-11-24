# Multi-Clinic Subscription Limits & Monetization

## 1. Overview & Tiered Quotas

Multi-location expansion and white-label capabilities are monetized through the SaaS subscription plan tiers:

| Tier | Price (Monthly / Yearly) | Max Branches | Custom Domains | White-Label Branding | Advanced Analytics |
|---|---|---|---|---|---|
| **Free** | ₹0 / mo | 1 (Single Location) | No | No (Platform watermark) | No |
| **Starter** | ₹2,999 / mo (₹29,990 / yr) | 2 Branches | No | Basic (Logo & Name) | Basic |
| **Professional** | ₹7,999 / mo (₹79,990 / yr) | 5 Branches | Yes (1 Custom Domain) | Full Theme (Hex colors, banner, socials) | Full Branch BI |
| **Enterprise** | Custom / Contact Sales | Unlimited (`null`) | Yes (Unlimited) | Full Theme (Zero EazyDoc branding) | Full Enterprise BI |

---

## 2. Enforcement Architecture

Entitlement rules are enforced through `EntitlementService`:

### 2.1 Branch Creation Enforcement: `can_add_branch(organization)`
- Evaluates the active subscription of the organization's primary branch.
- Counts active, pending, and approved branches belonging to the organization.
- If current count $\ge$ `max_branches`, registration is rejected with HTTP 400 Bad Request and an informative message prompting an upgrade.

### 2.2 Custom Domain Enforcement: `can_use_custom_domain(clinic)`
- Checks `subscription.plan.allow_custom_domains`.
- Rejects custom apex domain registration if disabled on the active plan tier.

### 2.3 White-Label Theme Enforcement: `can_use_white_label(clinic)`
- Checks `subscription.plan.allow_white_label`.
- Blocks saving custom hex palettes or activating `is_custom_branding_enabled` unless permitted.

---

## 3. Non-Destructive Downgrade Policy

In the event of an organization downgrading (e.g. from Professional to Starter, or from Starter to Free):
1. **Zero Data Deletion**: Existing branches, doctor associations, and historical appointments are never deleted or modified.
2. **Read-Only / Lock Mode**: Over-limit branches remain accessible for viewing and fulfilling historical appointments.
3. **Provisioning Freeze**: Adding new physical branches or creating new custom domains is blocked until either the plan is upgraded or branch counts are brought within quota limits.
4. **Custom Domain Suspension**: Active custom domains over limit are marked inactive after a 7-day grace period, falling back to platform subdomains.
