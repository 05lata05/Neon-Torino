// A ring of light on the ground that marks a place where the player can do something (garage, businesses): short bars in a
// circle. Invented detail: the city has no such thing, it belongs to the game's signs.
#pragma once

#include "Components/InstancedStaticMeshComponent.h"
#include "CoreMinimal.h"
#include "Materials/MaterialInstanceDynamic.h"

namespace LightRing
{
	// glowing and see-through (unreal/scripts/weather_materials.py), plain paint until the art is imported.
	// Soft 1: a beam, with soft sides
	inline UMaterialInstanceDynamic* Light(UObject* Owner, const FLinearColor& Colour, float Soft)
	{
		UMaterialInterface* Base = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/Art/Materials/M_CityBeacon.M_CityBeacon"), nullptr, LOAD_NoWarn | LOAD_Quiet);
		Base = Base ? Base : LoadObject<UMaterialInterface>(nullptr, TEXT("/Engine/BasicShapes/BasicShapeMaterial.BasicShapeMaterial"));
		UMaterialInstanceDynamic* Made = UMaterialInstanceDynamic::Create(Base, Owner);
		Made->SetVectorParameterValue(TEXT("Color"), Colour);
		Made->SetScalarParameterValue(TEXT("Soft"), Soft);
		return Made;
	}

	// the bars, once: Mesh is the engine's cube (1 m), Radius in cm
	inline void Build(UInstancedStaticMeshComponent& Ring, float Radius)
	{
		constexpr int32 Bars = 40;
		const float Length = 2.f * PI * Radius / Bars;
		TArray<FTransform> Places;
		for (int32 i = 0; i < Bars; ++i)
		{
			const float Angle = 360.f * i / Bars;
			Places.Add(FTransform(FRotator(0.f, Angle + 90.f, 0.f), FRotator(0.f, Angle, 0.f).RotateVector(FVector(Radius, 0.f, 0.f)), FVector(Length * 0.0065f, 0.14f, 0.05f)));
		}
		Ring.ClearInstances();
		Ring.AddInstances(Places, false);
		Ring.UpdateBounds();
	}
}
