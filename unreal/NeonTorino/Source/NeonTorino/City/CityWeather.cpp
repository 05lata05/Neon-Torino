#include "CityWeather.h"

#include "Camera/PlayerCameraManager.h"
#include "Components/DirectionalLightComponent.h"
#include "Components/ExponentialHeightFogComponent.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "Components/PostProcessComponent.h"
#include "Components/SkyAtmosphereComponent.h"
#include "Components/SpotLightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "City/CitySystems.h"
#include "GameFramework/Pawn.h"
#include "Kismet/GameplayStatics.h"
#include "Kismet/KismetMaterialLibrary.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Materials/MaterialParameterCollection.h"
#include "NeonTorinoPawn.h"
#include "PersonMesh.h"
#include "Transit/CityTraffic.h"
#include "UObject/UObjectIterator.h"

DEFINE_LOG_CATEGORY_STATIC(LogCityWeather, Log, All);

namespace
{
	constexpr float Latitude = 45.05f; // degrees
	const TCHAR* const DiarySlot = TEXT("NeonTorinoDiary");

	// share of the lit windows at every hour
	float LitWindows(float Hour)
	{
		static const float At[][2] = {{0, .16f}, {1.5f, .06f}, {5, .05f}, {6.5f, .28f}, {8, .3f}, {16, .25f}, {19, .5f}, {21.5f, .52f}, {23, .32f}, {24, .16f}};
		for (int32 i = 1; i < int32(UE_ARRAY_COUNT(At)); ++i)
		{
			if (Hour <= At[i][0])
			{
				return FMath::Lerp(At[i - 1][1], At[i][1], (Hour - At[i - 1][0]) / (At[i][0] - At[i - 1][0]));
			}
		}
		return 0.16f;
	}
}

ACityWeather::ACityWeather()
{
	PrimaryActorTick.bCanEverTick = true;
	Root = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
	RootComponent = Root;
	Moon = CreateDefaultSubobject<UDirectionalLightComponent>(TEXT("Moon"));
	Moon->SetupAttachment(Root);
	Moon->SetMobility(EComponentMobility::Movable);
	Moon->SetRelativeRotation(FRotator(-52.f, 130.f, 0.f));
	Moon->SetLightColor(FLinearColor(0.55f, 0.7f, 1.f));
	Moon->SetIntensity(0.f);
	Moon->SetAtmosphereSunLight(true);
	Moon->SetAtmosphereSunLightIndex(1);
	Moon->SetVisibility(false);
	Look = CreateDefaultSubobject<UPostProcessComponent>(TEXT("Look"));
	Look->SetupAttachment(Root);
	Look->bUnbound = true;
}

UMaterialInterface* ACityWeather::Letters()
{
	return LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/Art/Materials/M_CityLetters.M_CityLetters"), nullptr, LOAD_NoWarn | LOAD_Quiet);
}

UMaterialInterface* ACityWeather::Shining(UObject* Outer, const FLinearColor& Colour)
{
	UMaterialInterface* Base = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/Art/Materials/M_CityGlow.M_CityGlow"), nullptr, LOAD_NoWarn | LOAD_Quiet);
	if (!Base)
	{
		return nullptr;
	}
	UMaterialInstanceDynamic* M = UMaterialInstanceDynamic::Create(Base, Outer);
	M->SetVectorParameterValue(TEXT("Color"), Colour);
	return M;
}

void ACityWeather::BeginPlay()
{
	Super::BeginPlay();
	for (TObjectIterator<UDirectionalLightComponent> It; It; ++It)
	{
		if (It->GetWorld() == GetWorld() && *It != Moon && It->IsRegistered())
		{
			Sun = *It;
			SunPower = Sun->Intensity;
		}
	}
	for (TObjectIterator<UExponentialHeightFogComponent> It; It; ++It)
	{
		if (It->GetWorld() == GetWorld() && It->IsRegistered())
		{
			Fog = *It;
			FogDensity = Fog->FogDensity;
		}
	}
	for (TObjectIterator<USkyAtmosphereComponent> It; It; ++It)
	{
		if (It->GetWorld() == GetWorld() && It->IsRegistered())
		{
			Air = *It;
		}
	}
	Values = LoadObject<UMaterialParameterCollection>(nullptr, TEXT("/Game/Art/Materials/MPC_City.MPC_City"), nullptr, LOAD_NoWarn | LOAD_Quiet);
	if (UMaterialInterface* Base = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/Art/Materials/M_CityRain.M_CityRain"), nullptr, LOAD_NoWarn | LOAD_Quiet))
	{
		Drops = UMaterialInstanceDynamic::Create(Base, this);
	}
	if (!Sun || !Values || !Drops)
	{
		UE_LOG(LogCityWeather, Warning, TEXT("City weather: %s%smissing (run import_art.bat)"), Sun ? TEXT("") : TEXT("sun "), Values && Drops ? TEXT("") : TEXT("materials "));
	}
	auto MakeSpot = [this](float Inner, float Outer, float Reach, const FLinearColor& Colour)
	{
		USpotLightComponent* L = NewObject<USpotLightComponent>(this);
		L->SetupAttachment(Root);
		L->SetUsingAbsoluteLocation(true);
		L->SetUsingAbsoluteRotation(true);
		L->SetMobility(EComponentMobility::Movable);
		L->SetIntensityUnits(ELightUnits::Candelas);
		L->SetIntensity(0.f);
		L->SetInnerConeAngle(Inner);
		L->SetOuterConeAngle(Outer);
		L->SetAttenuationRadius(Reach);
		L->SetLightColor(Colour);
		L->SetCastShadows(false);
		L->SetVisibility(false);
		L->RegisterComponent();
		return L;
	};
	for (int32 i = 0; i < LampLights; ++i)
	{
		LampPool.Add(MakeSpot(35.f, 74.f, 2400.f, FLinearColor(1.f, 0.72f, 0.42f)));
	}
	for (int32 i = 0; i < CarLights + 2; ++i)
	{
		USpotLightComponent* L = MakeSpot(12.f, 34.f, i < 2 ? 5500.f : 3000.f, FLinearColor(1.f, 0.95f, 0.86f));
		L->SetCastShadows(i < 2);
		// an even beam: with the real falloff the car in front, a metre away in a queue, would be dazzling white
		L->bUseInverseSquaredFalloff = false;
		L->LightFalloffExponent = 3.f;
		L->MarkRenderStateDirty();
		CarPool.Add(L);
	}
	// on the two poles of the square (FLOODS in art/tools/build_piazza_santa_rita.py), towards the front of the Santuario
	for (const FVector& At : {FVector(-2750.f, 3050.f, 800.f), FVector(1700.f, 1450.f, 800.f)})
	{
		USpotLightComponent* L = MakeSpot(10.f, 40.f, 9000.f, FLinearColor(1.f, 0.8f, 0.55f));
		L->SetWorldLocationAndRotation(At, (FVector(-240.f, 4600.f, 1900.f) - At).Rotation());
		Floods.Add(L);
	}
	UMaterialInterface* Far = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/Art/Materials/M_CityMountains.M_CityMountains"), nullptr, LOAD_NoWarn | LOAD_Quiet);
	UStaticMesh* Alps = LoadObject<UStaticMesh>(nullptr, TEXT("/Game/Art/Life/SM_Life_Mountains.SM_Life_Mountains"), nullptr, LOAD_NoWarn | LOAD_Quiet);
	if (Far && Alps)
	{
		Mountains = NewObject<UStaticMeshComponent>(this);
		Mountains->SetupAttachment(Root);
		Mountains->SetUsingAbsoluteLocation(true);
		Mountains->SetMobility(EComponentMobility::Movable);
		Mountains->SetStaticMesh(Alps);
		Mountains->SetMaterial(0, Far);
		Mountains->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		Mountains->SetCastShadow(false);
		Mountains->SetRelativeRotation(FRotator(0.f, 90.f, 0.f)); // the south of the model is its front, +X
		Mountains->RegisterComponent();
	}
	Hour = FMath::Fmod(StartHour, 24.f);
	const UNeonTorinoDiary* Saved = Cast<UNeonTorinoDiary>(UGameplayStatics::LoadGameFromSlot(DiarySlot, 0));
	Today = CityCalendar::Get(StartDay >= 0 ? StartDay : Saved ? Saved->Day : CityCalendar::FirstDay);
	SetDay(Today.Index);
	Sky();
}

void ACityWeather::SetHour(float NewHour)
{
	if (NewHour >= 24.f)
	{
		SetDay(Today.Index + 1);
	}
	Hour = FMath::Fmod(FMath::Fmod(NewHour, 24.f) + 24.f, 24.f);
	LampTimer = 0.f;
	Sky();
}

void ACityWeather::SetRain(bool bOn, bool bNow)
{
	bRain = bOn;
	ByHand = 4.f;
	if (bNow)
	{
		Rain = Wet = bOn ? 1.f : 0.f;
	}
}

void ACityWeather::SetDay(int32 Index)
{
	Today = CityCalendar::Get(Index);
	UPersonMeshComponent::SetDay(Today);
	SunStep = -1.f;
	Snow = CityCalendar::Lying(Today.Index);
	if (Values)
	{
		UKismetMaterialLibrary::SetScalarParameterValue(this, Values, TEXT("Snowline"), CityCalendar::Snowline(Today.Index));
		UKismetMaterialLibrary::SetScalarParameterValue(this, Values, TEXT("Autumn"), CityCalendar::Autumn(Today.Index));
		UKismetMaterialLibrary::SetScalarParameterValue(this, Values, TEXT("Bare"), CityCalendar::Bare(Today.Index));
	}
	UNeonTorinoDiary* Page = NewObject<UNeonTorinoDiary>();
	Page->Day = Today.Index;
	UGameplayStatics::SaveGameToSlot(Page, DiarySlot, 0);
	UE_LOG(LogCityWeather, Log, TEXT("City weather: %s, %.0f to %.0f degrees, rain %.1f-%.1f%s"), *CityCalendar::Name(Today, false), Today.Lowest, Today.Highest,
		Today.RainFrom, Today.RainTo, Today.bSnow ? TEXT(" (snow)") : TEXT(""));
}

void ACityWeather::FindLamps()
{
	// every instance of the lamp model, whoever placed it (CityProps from OpenStreetMap, StreetScene from its file)
	Lamps.Reset();
	for (TObjectIterator<UInstancedStaticMeshComponent> It; It; ++It)
	{
		if (It->GetWorld() != GetWorld() || !It->GetStaticMesh() || It->GetStaticMesh()->GetName() != TEXT("SM_Lamp_Turin_A"))
		{
			continue;
		}
		for (int32 i = 0; i < It->GetInstanceCount(); ++i)
		{
			FTransform At;
			It->GetInstanceTransform(i, At, true);
			Lamps.Add(At.TransformPosition(FVector(104.f, 0.f, 675.f))); // under the lamp: art/tools/build_props.py
		}
	}
	UE_LOG(LogCityWeather, Log, TEXT("City weather: %d street lamps"), Lamps.Num());
}

void ACityWeather::PutOutLamp(const FVector& Foot)
{
	Lamps.RemoveAll([&Foot](const FVector& Head) { return FVector::DistSquared2D(Head, Foot) < 150.0 * 150.0; });
	LampTimer = 0.f;
}

void ACityWeather::Sky()
{
	// height and direction of the sun; the city lies with X = east, Y = south
	const float H = FMath::DegreesToRadians((Hour - CityCalendar::Noon(Today.Index)) * 15.f);
	const float Lat = FMath::DegreesToRadians(Latitude), Dec = FMath::DegreesToRadians(CityCalendar::Sun(Today.Index));
	const float Up = FMath::Sin(Lat) * FMath::Sin(Dec) + FMath::Cos(Lat) * FMath::Cos(Dec) * FMath::Cos(H);
	const float West = FMath::Cos(Dec) * FMath::Sin(H);
	const float South = FMath::Sin(Lat) * FMath::Cos(Dec) * FMath::Cos(H) - FMath::Cos(Lat) * FMath::Sin(Dec);
	const float Height = FMath::RadiansToDegrees(FMath::Asin(Up));
	Night = 1.f - FMath::SmoothStep(-7.f, 3.f, Height);
	if (Sun)
	{
		// in small steps: every move redraws all the shadows of the city
		if (FMath::Abs(Hour - SunStep) > 0.03f)
		{
			SunStep = Hour;
			// never from under the ground, where it would shine through the bottom of the walls: after sunset it fades instead
			Sun->SetWorldRotation(FVector(West, -South, -FMath::Max(Up, 0.012f)).Rotation());
		}
		Sun->SetIntensity(SunPower * FMath::Lerp(1.f, 0.16f, Rain) * FMath::SmoothStep(-7.f, 1.5f, Height));
		Sun->SetVisibility(Height > -7.f);
	}
	Moon->SetVisibility(Night > 0.3f);
	Moon->SetIntensity(0.22f * FMath::SmoothStep(0.3f, 1.f, Night) * FMath::Lerp(1.f, 0.3f, Rain));
	for (USpotLightComponent* L : Floods)
	{
		L->SetVisibility(Night > 0.4f);
		L->SetIntensity(1500.f * FMath::SmoothStep(0.4f, 0.8f, Night));
	}
	if (Fog)
	{
		// the haze of the plain: thicker in the early morning and in the rain; at night it takes the colour of the lamps
		const float Morning = FMath::Exp(-FMath::Square((Hour - 7.f) / 1.8f));
		Fog->SetFogDensity(FogDensity * (1.f + 1.6f * Morning + 0.7f * Rain + 0.5f * Night + 4.f * Today.Haze * (1.f - 0.6f * FMath::SmoothStep(9.f, 13.f, Hour))));
		Fog->SetFogInscatteringColor(FLinearColor(0.013f, 0.011f, 0.013f) * Night * (1.f + Rain) + FLinearColor(0.10f, 0.115f, 0.13f) * (Rain * (1.f - Night)));
	}
	if (Air)
	{
		// a grey sky when it rains
		Air->SetMieScatteringScale(0.003996f * (1.f + 9.f * Rain));
		Air->SetRayleighScatteringScale(0.0331f * (1.f - 0.75f * Rain));
	}
	// the eye gets used to the dark, but not so much that night looks like day (EV100)
	FPostProcessSettings& S = Look->Settings;
	S.bOverride_AutoExposureMinBrightness = true;
	S.bOverride_AutoExposureMaxBrightness = true;
	S.AutoExposureMinBrightness = FMath::Lerp(-3.f, -0.4f, Night);
	S.AutoExposureMaxBrightness = 12.f;
	S.bOverride_AutoExposureBias = true;
	S.AutoExposureBias = FMath::Lerp(-0.2f, 0.9f, Night) + 1.5f * FMath::Exp(-FMath::Square((Height - 0.5f) / 5.f)) * (1.f - 0.5f * Night); // light walls keep their colour in the sun; a little help in dark streets
	S.bOverride_BloomIntensity = true;
	S.BloomIntensity = FMath::Lerp(0.675f, 1.1f, Night);
	if (Values)
	{
		UKismetMaterialLibrary::SetScalarParameterValue(this, Values, TEXT("Night"), Night);
		// fewer lights in the weeks of August when the city is empty, and on Saturday night
	const float Home = Today.Month == 8 && Today.Date > 7 && Today.Date < 24 ? 0.55f : Today.Weekday == 5 && Hour > 20.f ? 0.8f : 1.f;
	UKismetMaterialLibrary::SetScalarParameterValue(this, Values, TEXT("Windows"), LitWindows(Hour) * Home);
		UKismetMaterialLibrary::SetScalarParameterValue(this, Values, TEXT("Wet"), Wet);
		UKismetMaterialLibrary::SetScalarParameterValue(this, Values, TEXT("Rain"), Today.bSnow ? 0.f : Rain);
		UKismetMaterialLibrary::SetScalarParameterValue(this, Values, TEXT("Snow"), Snow);
		UKismetMaterialLibrary::SetScalarParameterValue(this, Values, TEXT("Murk"), FMath::Clamp(1.1f * Rain + 1.4f * Today.Haze, 0.f, 1.f));
	}
}

void ACityWeather::Shelter(const FVector& Eye, float Dt)
{
	// no drops in front of a camera that is under a roof
	FHitResult Hit;
	FCollisionQueryParams Params(SCENE_QUERY_STAT(WeatherRoof), false, this);
	const bool bRoof = Rain > 0.01f && GetWorld()->LineTraceSingleByObjectType(Hit, Eye, Eye + FVector(0, 0, 6000.f), FCollisionObjectQueryParams(ECC_WorldStatic), Params);
	Open = FMath::FInterpConstantTo(Open, bRoof ? 0.f : 1.f, Dt, 3.f);
	if (Drops)
	{
		Drops->SetScalarParameterValue(TEXT("Amount"), Rain * Open);
		Drops->SetScalarParameterValue(TEXT("Flakes"), Today.bSnow ? 1.f : 0.f);
		Drops->SetScalarParameterValue(TEXT("Light"), FMath::Lerp(0.35f, 0.05f, Night));
		Look->AddOrUpdateBlendable(Drops, Rain * Open > 0.01f ? 1.f : 0.f);
	}
}

void ACityWeather::PlaceLampLights(const FVector& Eye)
{
	const float Power = FMath::SmoothStep(0.35f, 0.6f, Night) * 95.f; // candelas
	TArray<TPair<double, int32>> Near;
	if (Power > 0.f)
	{
		constexpr double Reach = 13000.0;
		for (int32 i = 0; i < Lamps.Num(); ++i)
		{
			const double D = FVector::DistSquared2D(Lamps[i], Eye);
			if (D < Reach * Reach)
			{
				Near.Emplace(D, i);
			}
		}
		Near.Sort([](const TPair<double, int32>& A, const TPair<double, int32>& B) { return A.Key < B.Key; });
	}
	// a light that stays keeps its lamp; the farthest ones fade, so that none is seen going on or off
	const double Last = Near.Num() > LampPool.Num() ? FMath::Sqrt(Near[LampPool.Num()].Key) : 13000.0;
	for (int32 k = 0; k < LampPool.Num(); ++k)
	{
		USpotLightComponent* L = LampPool[k];
		const bool bOn = Near.IsValidIndex(k);
		L->SetVisibility(bOn);
		if (bOn)
		{
			L->SetWorldLocationAndRotation(Lamps[Near[k].Value], FRotator(-90.f, 0.f, 0.f));
			L->SetIntensity(Power * float(FMath::Clamp((Last - FMath::Sqrt(Near[k].Key)) / 1500.0, 0.0, 1.0)));
		}
	}
}

void ACityWeather::PlaceCarLights(const FVector& Eye)
{
	const float On = FMath::Max(FMath::SmoothStep(0.25f, 0.5f, Night), Rain > 0.3f ? 0.5f : 0.f);
	int32 Mine = 0, Used = 2; // the first two, the only ones with shadows, are the player's
	auto Beam = [&](USpotLightComponent* L, const FTransform& Car, float Forward, float Side, float Power)
	{
		const FRotator Face = Car.Rotator();
		L->SetWorldLocationAndRotation(Car.TransformPositionNoScale(FVector(Forward, Side, 68.f)), FRotator(Face.Pitch - 5.f, Face.Yaw, 0.f));
		L->SetIntensity(Power * On);
		L->SetVisibility(true);
	};
	if (On > 0.f && CarPool.Num() >= 2)
	{
		const APawn* Pawn = UGameplayStatics::GetPlayerPawn(this, 0);
		if (Pawn && Pawn->IsA(ANeonTorinoPawn::StaticClass()))
		{
			for (const float Side : {-62.f, 62.f})
			{
				Beam(CarPool[Mine++], Pawn->GetActorTransform(), 225.f, Side, 3.f);
			}
		}
		TArray<FTransform> Cars;
		if (ACityTraffic* const It = FindSystem<ACityTraffic>(GetWorld()))
		{
			It->GetDrivingCars(Cars);
		}
		Cars.Sort([&Eye](const FTransform& A, const FTransform& B)
			{ return FVector::DistSquared(A.GetLocation(), Eye) < FVector::DistSquared(B.GetLocation(), Eye); });
		for (int32 i = 0; i < Cars.Num() && Used < CarPool.Num(); ++i)
		{
			if (FVector::Dist(Cars[i].GetLocation(), Eye) < 12000.0)
			{
				Beam(CarPool[Used++], Cars[i], 225.f, 0.f, 3.f);
			}
		}
	}
	for (int32 i = 0; i < CarPool.Num(); ++i)
	{
		if (i < 2 ? i >= Mine : i >= Used)
		{
			CarPool[i]->SetVisibility(false);
		}
	}
}

void ACityWeather::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	const float Hours = DayMinutes > 0.f ? DeltaSeconds * 24.f / (DayMinutes * 60.f) : 0.f;
	Hour += Hours;
	if (Hour >= 24.f)
	{
		Hour -= 24.f;
		SetDay(Today.Index + 1);
	}
	if (bChangingWeather)
	{
		ByHand -= Hours;
		if (ByHand <= 0.f)
		{
			bRain = Hour >= Today.RainFrom && Hour < Today.RainTo;
		}
	}
	Rain = FMath::FInterpConstantTo(Rain, bRain ? 1.f : 0.f, DeltaSeconds, 1.f / 12.f); // seconds
	Wet = FMath::FInterpConstantTo(Wet, bRain ? 1.f : 0.f, DeltaSeconds, bRain ? 1.f / 20.f : 1.f / 120.f);
	// two hours of snow cover the lawns; above 1 degree it melts
	Snow = FMath::Clamp(Snow + (IsSnowing() ? Hours * 0.3f : -Hours * 0.006f * FMath::Max(0.f, GetTemperature() - 1.f)), 0.f, 1.f);
	Sky();

	const APlayerCameraManager* Camera = UGameplayStatics::GetPlayerCameraManager(this, 0);
	if (!Camera)
	{
		return;
	}
	const FVector Eye = Camera->GetCameraLocation();
	Shelter(Eye, DeltaSeconds);
	if (Mountains)
	{
		Mountains->SetWorldLocation(FVector(Eye.X, Eye.Y, 0.0));
	}
	PlaceCarLights(Eye);
	// the actors that place the lamps start after this one: look again a few times
	FindTimer -= DeltaSeconds;
	if (Finds < 3 && FindTimer <= 0.f)
	{
		FindTimer = 2.f;
		++Finds;
		FindLamps();
	}
	LampTimer -= DeltaSeconds;
	if (LampTimer <= 0.f)
	{
		LampTimer = 0.1f;
		PlaceLampLights(Eye);
	}
}
