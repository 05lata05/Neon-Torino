#include "RaceRivals.h"

#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "Materials/MaterialInterface.h"
#include "Transit/CarModels.h"
#include "CarSpecs.h"

DEFINE_LOG_CATEGORY_STATIC(LogRivals, Log, All);

namespace
{
	constexpr float RoadZ = 8.f;       // cm, tools/export_gltf.mjs
	constexpr float Lane = 170.f;      // cm right of the middle, away from the parked cars
	constexpr float Top = 2400.f;      // cm/s
	constexpr float SideGrip = 650.f;  // cm/s2 in the bends
	constexpr float Brakes = 650.f, Push = 420.f;
}

ARaceRivals::ARaceRivals()
{
	PrimaryActorTick.bCanEverTick = true;
	RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
}

void ARaceRivals::Begin(const TArray<FVector2D>& Way, const float (&Seconds)[Num])
{
	// a point every 3 m, then the corners rounded as a driver would
	for (int32 i = 0; i + 1 < Way.Num(); ++i)
	{
		const int32 Pieces = FMath::Max(1, FMath::RoundToInt(FVector2D::Distance(Way[i], Way[i + 1]) / Step));
		for (int32 k = 0; k < Pieces; ++k)
		{
			Line.Add(FMath::Lerp(Way[i], Way[i + 1], double(k) / Pieces));
		}
	}
	if (Line.Num() < 20)
	{
		Destroy();
		return;
	}
	for (int32 Pass = 0; Pass < 2; ++Pass)
	{
		const TArray<FVector2D> Old = Line;
		for (int32 i = 2; i + 2 < Line.Num(); ++i)
		{
			Line[i] = (Old[i - 2] + Old[i - 1] + Old[i] + Old[i + 1] + Old[i + 2]) / 5.0;
		}
	}
	Length = (Line.Num() - 1) * Step;

	// how fast each point can be taken: by its bend, then by what the brakes and the engine can do
	Fast.Init(Top, Line.Num());
	for (int32 i = 3; i + 3 < Line.Num(); ++i)
	{
		const FVector2D A = Line[i] - Line[i - 3], B = Line[i + 3] - Line[i];
		const double Turn = FMath::Abs(FMath::Atan2(FVector2D::CrossProduct(A, B), FVector2D::DotProduct(A, B)));
		const double Radius = (A.Size() + B.Size()) / 2 / FMath::Max(Turn, 0.001);
		Fast[i] = FMath::Clamp(float(FMath::Sqrt(SideGrip * Radius)), 450.f, Top);
	}
	Fast[0] = 300.f;
	float Time = 0.f;
	for (int32 i = 1; i < Fast.Num(); ++i)
	{
		Fast[i] = FMath::Min(Fast[i], FMath::Sqrt(FMath::Square(Fast[i - 1]) + 2.f * Push * Step));
	}
	for (int32 i = Fast.Num() - 2; i >= 0; --i)
	{
		Fast[i] = FMath::Min(Fast[i], FMath::Sqrt(FMath::Square(Fast[i + 1]) + 2.f * Brakes * Step));
		Time += Step / Fast[i];
	}

	const TArray<UMaterialInterface*> Paints = CarModels::LoadPaints();
	UStaticMesh* Wheel = CarModels::LoadWheel();
	const int32 First = FMath::RandRange(0, 100);
	for (int32 k = 0; k < Num; ++k)
	{
		FRaceRival Car;
		Car.Model = UCarSpecs::Pick(FMath::FRand());
		Car.Pace = FMath::Clamp(Time / FMath::Max(1.f, Seconds[k]), 0.6f, 1.35f);
		Car.S = 900.f + 750.f * (Num - 1 - k); // the fastest at the back: it has to overtake
		Car.Side = Car.Wanted = k % 2 ? -Lane : Lane;
		UStaticMesh* Mesh = CarModels::LoadBody(Car.Model);
		if (!Mesh)
		{
			break; // the Blender models are not imported yet: a race against the clock only
		}
		Car.Body = NewObject<UStaticMeshComponent>(this);
		Car.Body->SetupAttachment(RootComponent);
		Car.Body->SetMobility(EComponentMobility::Movable);
		Car.Body->SetStaticMesh(Mesh);
		if (!Paints.IsEmpty())
		{
			Car.Body->SetMaterial(0, Paints[(First + 3 * k) % Paints.Num()]);
		}
		Car.Body->SetCollisionProfileName(TEXT("BlockAllDynamic"));
		Car.Body->SetCollisionObjectType(ECC_Vehicle); // the traffic brakes for them
		Car.Body->RegisterComponent();
		if (UStaticMesh* Glass = CarModels::LoadGlass(Car.Model))
		{
			UStaticMeshComponent* C = NewObject<UStaticMeshComponent>(this);
			C->SetupAttachment(Car.Body);
			C->SetMobility(EComponentMobility::Movable);
			C->SetStaticMesh(Glass);
			C->SetCollisionEnabled(ECollisionEnabled::NoCollision);
			C->RegisterComponent();
		}
		const FCarModel& Model = CarModels::Get(Car.Model);
		for (int32 w = 0; Wheel && w < 4; ++w)
		{
			UStaticMeshComponent* C = NewObject<UStaticMeshComponent>(this);
			C->SetupAttachment(Car.Body);
			C->SetMobility(EComponentMobility::Movable);
			C->SetStaticMesh(Wheel);
			C->SetCollisionEnabled(ECollisionEnabled::NoCollision);
			C->SetRelativeLocation(FVector(w < 2 ? Model.FrontAxle : Model.RearAxle, w % 2 ? Model.HalfTrack : -Model.HalfTrack, Model.WheelRadius));
			C->RegisterComponent();
			Car.Wheels.Add(C);
		}
		Rivals.Add(Car);
	}
	UE_LOG(LogRivals, Log, TEXT("Race of %.0f m: the line takes %.0f s, paces %.2f %.2f %.2f"), Length * 0.01f, Time,
		Rivals.Num() > 0 ? Rivals[0].Pace : 0.f, Rivals.Num() > 1 ? Rivals[1].Pace : 0.f, Rivals.Num() > 2 ? Rivals[2].Pace : 0.f);
	Tick(0.f);
}

int32 ARaceRivals::GetAhead() const
{
	int32 Ahead = 0;
	for (const FRaceRival& Car : Rivals)
	{
		Ahead += Car.S > PlayerS;
	}
	return Ahead;
}

void ARaceRivals::At(float S, FVector2D& P, FVector2D& Dir) const
{
	const float T = FMath::Clamp(S / Step, 0.f, Line.Num() - 1.001f);
	const int32 i = FMath::Clamp(int32(T), 0, Line.Num() - 2);
	P = FMath::Lerp(Line[i], Line[i + 1], double(T - i));
	// from a little behind to a little ahead, so the nose turns smoothly
	const FVector2D Back = FMath::Lerp(Line[FMath::Max(0, i - 1)], Line[i], double(T - i)), Front = i + 2 < Line.Num() ? FMath::Lerp(Line[i + 1], Line[i + 2], double(T - i)) : Line[i + 1];
	Dir = (Front - Back).GetSafeNormal();
}

void ARaceRivals::Look(FRaceRival& Car, const FVector2D& P, const FVector2D& Dir)
{
	const FVector D(Dir.X, Dir.Y, 0.0), Right(-Dir.Y, Dir.X, 0.0);
	const float Reach = 500.f + Car.Speed * 1.1f;
	FCollisionObjectQueryParams Objects;
	for (const ECollisionChannel Kind : {ECC_Pawn, ECC_Vehicle, ECC_PhysicsBody})
	{
		Objects.AddObjectTypesToQuery(Kind);
	}
	FCollisionQueryParams Params(SCENE_QUERY_STAT(RivalAhead), false);
	Params.AddIgnoredComponent(Car.Body.Get());
	const auto FreeAt = [&](float Side)
	{
		const FVector From = FVector(P.X, P.Y, RoadZ + 80.f) + Right * Side + D * (CarModels::Get(Car.Model).HalfLength + 30.f);
		FHitResult Hit;
		return GetWorld()->SweepSingleByObjectType(Hit, From, From + D * Reach, D.ToOrientationQuat(), Objects, FCollisionShape::MakeBox(FVector(20.f, 95.f, 50.f)), Params) ? Hit.Distance : 1e9f;
	};
	Car.Free = FreeAt(Car.Side);
	if (Car.Free < Reach)
	{
		const float Other = Car.Wanted > 0.f ? -Lane : Lane;
		if (FreeAt(Other) > Car.Free + 300.f)
		{
			Car.Wanted = Other;
		}
	}
	else if (Car.Wanted < 0.f && FMath::Abs(Car.Side - Car.Wanted) < 20.f && FreeAt(Lane) > 1e8f)
	{
		Car.Wanted = Lane; // back to its own side
	}
}

void ARaceRivals::Tick(float Dt)
{
	Super::Tick(Dt);
	Age += Dt;
	GoneFor += bGone ? Dt : 0.f;
	if (GoneFor > 12.f)
	{
		Destroy();
		return;
	}
	for (FRaceRival& Car : Rivals)
	{
		FVector2D P, Dir;
		At(Car.S, P, Dir);
		if (Age >= Car.NextLook)
		{
			Car.NextLook = Age + 0.12f;
			Look(Car, P, Dir);
		}
		const bool bHome = Car.S >= Length - 100.f;
		// a race stays a race: up to a sixth faster or slower, by how far the player is (cm)
		const float Heart = FMath::Clamp(1.f + (PlayerS - Car.S) / 90000.f, 0.85f, 1.16f);
		float Goal = Age < 1.5f || bHome ? 0.f : Fast[FMath::Clamp(int32(Car.S / Step), 0, Fast.Num() - 1)] * Car.Pace * Heart;
		// something in the way: behind it, unless it stands there for long
		if (Car.Free < 1e8f && Car.Blocked < 4.f)
		{
			Goal = FMath::Min(Goal, FMath::Sqrt(2.f * Brakes * FMath::Max(0.f, Car.Free - 150.f)));
		}
		Car.Blocked = !bHome && Age > 2.f && Car.Speed < 100.f ? Car.Blocked + Dt : Car.Blocked >= 4.f && Car.Blocked < 6.f ? Car.Blocked + Dt : 0.f;
		Car.Body->SetCollisionEnabled(Car.Blocked >= 4.f ? ECollisionEnabled::NoCollision : ECollisionEnabled::QueryAndPhysics);
		Car.Speed = FMath::Clamp(Goal, Car.Speed - Brakes * 1.6f * Dt, Car.Speed + Push * 1.4f * Dt);
		Car.S = FMath::Min(Length, Car.S + Car.Speed * Dt);
		const float Before = Car.Side;
		Car.Side = FMath::FInterpConstantTo(Car.Side, Car.Wanted, Dt, FMath::Min(350.f, Car.Speed * 0.25f));

		At(Car.S, P, Dir);
		const FVector2D Right(-Dir.Y, Dir.X);
		P += Right * Car.Side;
		const float Drift = Dt > 0.f && Car.Speed > 50.f ? FMath::RadiansToDegrees(FMath::Atan2((Car.Side - Before) / Dt, Car.Speed)) : 0.f;
		const float Yaw = float(FMath::RadiansToDegrees(FMath::Atan2(Dir.Y, Dir.X))) + Drift;
		const float Was = float(Car.Body->GetComponentRotation().Yaw);
		Car.Body->SetWorldLocationAndRotation(FVector(P.X, P.Y, RoadZ), FRotator(0.f, Yaw, 0.f));
		const FCarModel& Model = CarModels::Get(Car.Model);
		Car.Spin = FMath::Fmod(Car.Spin + FMath::RadiansToDegrees(Car.Speed * Dt / Model.WheelRadius), 360.f);
		const float Turn = Dt > 0.f && Car.Speed > 30.f ? FMath::DegreesToRadians(FMath::FindDeltaAngleDegrees(Was, Yaw)) / (Car.Speed * Dt) : 0.f;
		const float Steer = FMath::Clamp(FMath::RadiansToDegrees(FMath::Atan(Turn * (Model.FrontAxle - Model.RearAxle))), -35.f, 35.f);
		for (int32 k = 0; k < Car.Wheels.Num(); ++k)
		{
			const bool bLeft = k % 2 == 0; // as in Transit/CityTraffic: the outside of the model is towards +Y
			const FQuat Roll(FVector::RightVector, FMath::DegreesToRadians(bLeft ? -Car.Spin : Car.Spin));
			const FQuat Side(FVector::UpVector, FMath::DegreesToRadians((bLeft ? 180.f : 0.f) + (k < 2 ? Steer : 0.f)));
			Car.Wheels[k]->SetRelativeRotation(Side * Roll);
		}
	}
}
