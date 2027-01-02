#include "LentPeople.h"

#include "City/CitySystems.h"
#include "CityCalendar.h"
#include "CityWeather.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/World.h"
#include "GameFramework/Pawn.h"
#include "GameFramework/PlayerController.h"

ALentPeople::ALentPeople()
{
	PrimaryActorTick.bCanEverTick = true;
	Root = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
	RootComponent = Root;
}

void ALentPeople::MakePlaces(int32 Num, TArray<TObjectPtr<USceneComponent>>& Out)
{
	for (int32 i = 0; i < Num; ++i)
	{
		USceneComponent* C = CreateDefaultSubobject<USceneComponent>(*FString::Printf(TEXT("Place%d"), i));
		C->SetupAttachment(Root);
		C->SetMobility(EComponentMobility::Movable);
		Out.Add(C);
	}
}

void ALentPeople::CastNoShadows()
{
	TArray<UStaticMeshComponent*> Parts;
	GetComponents(Parts);
	for (UStaticMeshComponent* Part : Parts)
	{
		Part->SetCastShadow(false);
	}
}

const APawn* ALentPeople::FindPlayer()
{
	if (!Weather)
	{
		Weather = FindSystem<ACityWeather>(GetWorld());
	}
	const APlayerController* Controller = GetWorld()->GetFirstPlayerController();
	return Controller && Weather ? Controller->GetPawn() : nullptr;
}

bool ALentPeople::IsTimeToLook(float Every)
{
	if (Clock < NextLook)
	{
		return false;
	}
	NextLook = Clock + Every;
	return true;
}

void ALentPeople::GetView(FVector& Eye, FVector& Ahead) const
{
	FRotator Turn;
	GetWorld()->GetFirstPlayerController()->GetPlayerViewPoint(Eye, Turn);
	Ahead = Turn.Vector();
}

bool ALentPeople::HasJumped(const FVector& Eye, double Far)
{
	const FCityDay& Day = Weather->GetDay();
	const float Hour = Weather->GetHour();
	const bool bAll = Day.Index != SeenDay || FMath::Abs(Hour - SeenHour) > 0.2f || FVector::Dist(Eye, SeenEye) > Far;
	SeenDay = Day.Index;
	SeenHour = Hour;
	SeenEye = Eye;
	return bAll;
}

bool ALentPeople::CanSeeHead(const FVector& Eye, const FVector& Ahead, const FVector& Head, double Watched) const
{
	const FVector Way = Head - Eye;
	const double Far = Way.Size();
	if (Far > Watched || (Far > 150.0 && FVector::DotProduct(Way / Far, Ahead) < 0.5))
	{
		return false;
	}
	FCollisionQueryParams Params(SCENE_QUERY_STAT(LentPeople), false, this);
	if (const APlayerController* Controller = GetWorld()->GetFirstPlayerController())
	{
		Params.AddIgnoredActor(Controller->GetPawn());
	}
	FHitResult Hit;
	// an eye that is inside a cupboard hides nobody
	return !GetWorld()->LineTraceSingleByObjectType(Hit, Eye, Head, FCollisionObjectQueryParams(ECC_WorldStatic), Params) || Hit.bStartPenetrating;
}
