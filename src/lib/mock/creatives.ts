import type { Creative } from "@/lib/types";

export const creatives: Creative[] = [
  {
    id: "creative-1",
    name: "Fort Jesus Experience Creative",
    headline: "Discover Fort Jesus",
    primaryText:
      "Step into centuries of history on the Mombasa coast. Book your guided Fort Jesus experience today.",
    cta: "Book Now",
    status: "active",
    imageUrl: "/creatives/fort-jesus.jpg",
    spend: 12400,
    results: 98,
    ctr: 2.4,
    campaignIds: ["camp-1"],
  },
  {
    id: "creative-2",
    name: "Water Taxi Sunset",
    headline: "Cross the Creek in Style",
    primaryText:
      "Skip the traffic. Our water taxi gets you across Mombasa in minutes. Fast, scenic, affordable.",
    cta: "Learn More",
    status: "active",
    imageUrl: "/creatives/water-taxi.jpg",
    spend: 9800,
    results: 67,
    ctr: 1.9,
    campaignIds: ["camp-2"],
  },
  {
    id: "creative-3",
    name: "Weekend Escape Bundle",
    headline: "Your Coastal Weekend Awaits",
    primaryText:
      "Beach, culture, and cuisine — everything you need for the perfect Mombasa getaway.",
    cta: "Get Offer",
    status: "paused",
    imageUrl: "/creatives/weekend.jpg",
    spend: 5600,
    results: 41,
    ctr: 1.6,
    campaignIds: ["camp-3"],
  },
  {
    id: "creative-4",
    name: "Private Charter Luxury",
    headline: "Your Private Boat Awaits",
    primaryText:
      "Exclusive coastal charters for groups up to 12. Sunset cruises, island hops, and more.",
    cta: "Book Now",
    status: "active",
    imageUrl: "/creatives/boat.jpg",
    spend: 3200,
    results: 18,
    ctr: 3.1,
    campaignIds: ["camp-4"],
  },
];

export function getCreativeById(id: string): Creative | undefined {
  return creatives.find((c) => c.id === id);
}

export function getCreativesByCampaignId(campaignId: string): Creative[] {
  return creatives.filter((c) => c.campaignIds.includes(campaignId));
}
