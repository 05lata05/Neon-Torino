#include "TransitSubsystem.h"

#include "TramNetwork.h"
#include "CityTraffic.h"
#include "CityProps.h"
#include "FacadeKit.h"
#include "ShopInteriors.h"
#include "CityEvents.h"
#include "Fireworks.h"
#include "StreetScene.h"
#include "CityPeople.h"
#include "City/CityGroups.h"
#include "City/HomePeople.h"
#include "City/RoomPeople.h"
#include "CityWeather.h"
#include "City/CityAudio.h"
#include "City/StreetPhysics.h"
#include "Player/DeliverySystem.h"
#include "Player/CarGarage.h"
#include "Player/CityActivities.h"
#include "Player/PropertySystem.h"
#include "Player/Racket.h"
#include "Transit/PoliceHelicopter.h"
#include "Player/RoofTrack.h"
#include "Player/StuntRamps.h"
#include "Player/Weaponry.h"
#include "Engine/World.h"
#include "EngineUtils.h"

bool UTransitSubsystem::ShouldCreateSubsystem(UObject* Outer) const
{
	// only while playing (game or Play In Editor), not in the editor's own world
	const UWorld* World = Cast<UWorld>(Outer);
	return World && (World->WorldType == EWorldType::Game || World->WorldType == EWorldType::PIE);
}

void UTransitSubsystem::OnWorldBeginPlay(UWorld& InWorld)
{
	Super::OnWorldBeginPlay(InWorld);
	if (!InWorld.GetMapName().Contains(TEXT("SantaRita")))
	{
		return;
	}
	// spawn each one unless it was already placed in the level (to tweak its settings)
	if (!TActorIterator<ATramNetwork>(&InWorld))
	{
		InWorld.SpawnActor<ATramNetwork>(ATramNetwork::StaticClass(), FTransform::Identity);
	}
	// the facade kit before the props: the props skip the shops whose sign is on a shop front of the kit
	if (!TActorIterator<AFacadeKit>(&InWorld))
	{
		InWorld.SpawnActor<AFacadeKit>(AFacadeKit::StaticClass(), FTransform::Identity);
	}
	if (!TActorIterator<AShopInteriors>(&InWorld))
	{
		InWorld.SpawnActor<AShopInteriors>(AShopInteriors::StaticClass(), FTransform::Identity);
	}
	if (!TActorIterator<ACityProps>(&InWorld))
	{
		InWorld.SpawnActor<ACityProps>(ACityProps::StaticClass(), FTransform::Identity);
	}
	if (!TActorIterator<ACityTraffic>(&InWorld))
	{
		InWorld.SpawnActor<ACityTraffic>(ACityTraffic::StaticClass(), FTransform::Identity);
	}
	if (!TActorIterator<ACityPeople>(&InWorld))
	{
		InWorld.SpawnActor<ACityPeople>(ACityPeople::StaticClass(), FTransform::Identity);
	}
	if (!TActorIterator<ADeliverySystem>(&InWorld))
	{
		InWorld.SpawnActor<ADeliverySystem>(ADeliverySystem::StaticClass(), FTransform::Identity);
		InWorld.SpawnActor<APropertySystem>(APropertySystem::StaticClass(), FTransform::Identity);
		InWorld.SpawnActor<APoliceHelicopter>(APoliceHelicopter::StaticClass(), FTransform::Identity);
		InWorld.SpawnActor<ARacket>(ARacket::StaticClass(), FTransform::Identity);
		InWorld.SpawnActor<ACarGarage>(ACarGarage::StaticClass(), FTransform::Identity);
		InWorld.SpawnActor<AStuntRamps>(AStuntRamps::StaticClass(), FTransform::Identity);
		InWorld.SpawnActor<ARoofTrack>(ARoofTrack::StaticClass(), FTransform::Identity);
		InWorld.SpawnActor<AWeaponry>(AWeaponry::StaticClass(), FTransform::Identity);
		InWorld.SpawnActor<ACityActivities>(ACityActivities::StaticClass(), FTransform::Identity);
		InWorld.SpawnActor<ACityEvents>(ACityEvents::StaticClass(), FTransform::Identity);
		InWorld.SpawnActor<ARoomPeople>(ARoomPeople::StaticClass(), FTransform::Identity);
		InWorld.SpawnActor<ACityGroups>(ACityGroups::StaticClass(), FTransform::Identity);
		InWorld.SpawnActor<AHomePeople>(AHomePeople::StaticClass(), FTransform::Identity);
		InWorld.SpawnActor<AFireworks>(AFireworks::StaticClass(), FTransform::Identity);
	}
	if (!TActorIterator<AStreetScene>(&InWorld))
	{
		InWorld.SpawnActor<AStreetScene>(AStreetScene::StaticClass(), FTransform::Identity);
	}
	if (!TActorIterator<ACityWeather>(&InWorld))
	{
		InWorld.SpawnActor<ACityWeather>(ACityWeather::StaticClass(), FTransform::Identity);
	}
	if (!TActorIterator<AStreetPhysics>(&InWorld))
	{
		InWorld.SpawnActor<AStreetPhysics>(AStreetPhysics::StaticClass(), FTransform::Identity);
	}
	if (!TActorIterator<ACityAudio>(&InWorld))
	{
		InWorld.SpawnActor<ACityAudio>(ACityAudio::StaticClass(), FTransform::Identity);
	}
}
