import { notFound } from "next/navigation";
import { fetchCampaign } from "@/lib/data/live";
import { mockAdsProvider } from "@/lib/providers";
import { CampaignDetailContent } from "@/components/campaigns/CampaignDetailContent";

interface CampaignDetailPageProps {
  params: Promise<{ id: string }>;
}

export const dynamic = "force-dynamic";

export default async function CampaignDetailPage({ params }: CampaignDetailPageProps) {
  const { id } = await params;
  const { data: campaign, live } = await fetchCampaign(id);

  if (!campaign) {
    notFound();
  }

  const adSets = mockAdsProvider.getAdSets(id);
  const creatives = mockAdsProvider.getCreatives(id);
  const insights = mockAdsProvider.getInsights(id);
  const activity = mockAdsProvider.getActivity(id);
  const performanceData = mockAdsProvider.getPerformanceData(14);

  return (
    <CampaignDetailContent
      campaign={campaign}
      live={live}
      adSets={adSets}
      creatives={creatives}
      insights={insights}
      activity={activity}
      performanceData={performanceData}
    />
  );
}
