import { mockAdsProvider } from "@/lib/providers";
import { CampaignsContent } from "@/components/campaigns/CampaignsContent";

export default function CampaignsPage() {
  const campaigns = mockAdsProvider.listCampaigns();
  return <CampaignsContent campaigns={campaigns} />;
}
