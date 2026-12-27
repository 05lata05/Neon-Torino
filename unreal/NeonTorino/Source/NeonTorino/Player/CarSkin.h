// Dresses the vehicle the player drives as one of the city cars (art/ASSETS.md, A6): the template's mesh is hidden, the
// physics stays the same, the body and four turning wheels of the car are hung on it.
// Invented details: the front wheels' angle follows the steering input, up to 32 degrees.
#pragma once

#include "CoreMinimal.h"
#include "Components/ActorComponent.h"
#include "CarSkin.generated.h"

class UMaterialInterface;
class UStaticMeshComponent;

UCLASS()
class UCarSkin : public UActorComponent
{
	GENERATED_BODY()

public:
	UCarSkin();

	// Model: index of CarModels; Paint: null keeps the model's own. Does nothing if the art is not imported.
	void Wear(int32 Model, UMaterialInterface* Paint);

	UStaticMeshComponent* GetBody() const { return Body; }
	int32 GetModel() const { return Worn; }
	// path of the material, empty: the model's own
	const FString& GetPaint() const { return PaintPath; }

	virtual void TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction) override;

private:
	UPROPERTY()
	TObjectPtr<UStaticMeshComponent> Body;
	UPROPERTY()
	TArray<TObjectPtr<UStaticMeshComponent>> Wheels; // front left, front right, rear left, rear right

	int32 Worn = INDEX_NONE;
	FString PaintPath;
	float Radius = 30.f;
	float Spin = 0.f; // degrees
	float Steer = 0.f;
};
