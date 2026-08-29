export interface CampaignTemplate {
  id: string;
  title: string;
  description: string;
  /** Objective + destination the backend will resolve for this template. */
  meta: string;
  prompt: string;
}

/**
 * Ready-to-run briefs. Each one names every field the campaign playbook needs:
 * objective, budget, duration, geo, interests, destination, and placement.
 */
export const campaignTemplates: CampaignTemplate[] = [
  {
    id: "whatsapp-sales",
    title: "WhatsApp sales enquiries",
    description:
      "Drive product enquiries straight into WhatsApp. Best when you sell by chat and have no website pixel.",
    meta: "Sales · WhatsApp · Facebook",
    prompt:
      'Create a sales campaign named "Curtains WhatsApp" with a total budget of 5000 running for 5 days. ' +
      "Target Nairobi, ages 25-55, interested in home decor, interior design, and curtains. " +
      "Destination is WhatsApp messages and placement is Facebook only.",
  },
  {
    id: "local-traffic",
    title: "Local store traffic",
    description:
      "Send nearby shoppers to your site or landing page. Uses link clicks, so no Pixel required.",
    meta: "Traffic · Website · Facebook + Instagram",
    prompt:
      'Create a traffic campaign named "Nairobi Store Visits" with a daily budget of 800 for 7 days. ' +
      "Target Nairobi within 10 miles, ages 22-45, interested in shopping and fashion. " +
      "Destination is my website, placements Facebook and Instagram.",
  },
  {
    id: "lead-gen",
    title: "Lead generation form",
    description:
      "Collect names and phone numbers with an instant form. Good for services and consultations.",
    meta: "Leads · Instant form · Automatic placements",
    prompt:
      'Create a leads campaign named "Interior Consult Leads" with a total budget of 12000 over 10 days. ' +
      "Target Nairobi and Mombasa, ages 28-60, interested in interior design and home improvement. " +
      "Destination is the instant form on the ad.",
  },
  {
    id: "awareness-launch",
    title: "New product launch reach",
    description:
      "Maximum reach for a launch week. Optimizes for people reached rather than clicks.",
    meta: "Awareness · Reach · Facebook + Instagram",
    prompt:
      'Create an awareness campaign named "Launch Week Reach" with a total budget of 20000 over 7 days. ' +
      "Target Kenya, ages 18-45, interested in home decor and online shopping. " +
      "Use Facebook and Instagram placements.",
  },
  {
    id: "retarget-engagement",
    title: "Re-engage past visitors",
    description:
      "Warm audience push on post engagement. Pair with a strong offer creative.",
    meta: "Engagement · Post engagement · Facebook",
    prompt:
      'Create an engagement campaign named "Repeat Buyers Push" with a daily budget of 500 for 14 days. ' +
      "Target Nairobi, ages 25-55, interested in home decor and furniture. Placement is Facebook only.",
  },
  {
    id: "messenger-bookings",
    title: "Messenger bookings",
    description:
      "Start booking conversations in Messenger. Requires a connected Facebook Page.",
    meta: "Sales · Messenger · Facebook",
    prompt:
      'Create a sales campaign named "Salon Bookings" with a total budget of 7000 over 5 days. ' +
      "Target Nairobi, ages 20-40, interested in beauty salons and hair care. " +
      "Destination is Messenger and placement is Facebook.",
  },
];

export const templatePrompts = campaignTemplates.map((template) => template.prompt);
