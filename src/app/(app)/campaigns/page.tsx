import { fetchCampaigns } from "@/lib/data/live";
import { CampaignsContent } from "@/components/campaigns/CampaignsContent";

export const dynamic = "force-dynamic";

export default async function CampaignsPage() {
  const { data: campaigns, live } = await fetchCampaigns();
  return <CampaignsContent campaigns={campaigns} live={live} />;
}
