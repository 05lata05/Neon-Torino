#include "TransitSubsystem.h"
#include "City/CityData.h"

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

// puts it in the city, unless it was already placed in the level (to tweak its settings)
template <class T>
void UTransitSubsystem::Begin(UWorld& World)
{
	if (!Find(T::StaticClass()))
	{
		World.SpawnActor<T>(T::StaticClass(), FTransform::Identity);
	}
}

AActor* UTransitSubsystem::Find(UClass* Class)
{
	TWeakObjectPtr<AActor>& Known = Found.FindOrAdd(Class);
	if (!Known.IsValid())
	{
		TActorIterator<AActor> It(GetWorld(), Class);
		Known = It ? *It : nullptr;
	}
	return Known.Get();
}

bool UTransitSubsystem::ShouldCreateSubsystem(UObject* Outer) const
{
	// only while playing (game or Play In Editor), not in the editor's own world
	const UWorld* World = Cast<UWorld>(Outer);
	return World && (World->WorldType == EWorldType::Game || World->WorldType == EWorldType::PIE);
}

void UTransitSubsystem::OnWorldBeginPlay(UWorld& InWorld)
{
	Super::OnWorldBeginPlay(InWorld);
	if (!FCityData::IsCity(&InWorld))
	{
		return;
	}
	// in this order: some look for those before them when they begin
	Begin<ATramNetwork>(InWorld);
	Begin<AFacadeKit>(InWorld); // before the props: they skip the shops whose sign is on a shop front of the kit
	Begin<AShopInteriors>(InWorld);
	Begin<ACityProps>(InWorld);
	Begin<ACityTraffic>(InWorld);
	Begin<ACityPeople>(InWorld);
	Begin<ADeliverySystem>(InWorld);
	Begin<APropertySystem>(InWorld);
	Begin<APoliceHelicopter>(InWorld);
	Begin<ARacket>(InWorld);
	Begin<ACarGarage>(InWorld);
	Begin<AStuntRamps>(InWorld);
	Begin<ARoofTrack>(InWorld);
	Begin<AWeaponry>(InWorld);
	Begin<ACityActivities>(InWorld);
	Begin<ACityEvents>(InWorld);
	Begin<ARoomPeople>(InWorld);
	Begin<ACityGroups>(InWorld);
	Begin<AHomePeople>(InWorld);
	Begin<AFireworks>(InWorld);
	Begin<AStreetScene>(InWorld);
	Begin<ACityWeather>(InWorld);
	Begin<AStreetPhysics>(InWorld);
	Begin<ACityAudio>(InWorld);
}
