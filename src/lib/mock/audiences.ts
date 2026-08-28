import type { Audience } from "@/lib/types";

export const audiences: Audience[] = [
  {
    id: "aud-1",
    name: "Mombasa Travelers",
    type: "interest",
    estimatedSize: 240000,
    source: "Meta Interest Targeting",
    status: "active",
    description: "People interested in travel and tourism in Mombasa and coastal Kenya.",
  },
  {
    id: "aud-2",
    name: "Website Visitors — 30 Days",
    type: "retargeting",
    estimatedSize: 12500,
    source: "Pixel",
    status: "active",
    description: "Users who visited your website in the last 30 days.",
  },
  {
    id: "aud-3",
    name: "Instagram Engagers",
    type: "custom",
    estimatedSize: 48200,
    source: "Instagram",
    status: "active",
    description: "People who engaged with your Instagram profile in the last 90 days.",
  },
  {
    id: "aud-4",
    name: "Previous Customers",
    type: "lookalike",
    estimatedSize: 180000,
    source: "Customer List",
    status: "active",
    description: "Lookalike audience based on past booking customers.",
  },
];
