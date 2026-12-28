// The racket: once the player owns a business, now and then three thugs of a rival gang stand in front of one of them and want money.
// The player has some minutes to go there and pay (B), or to send them away with fists or worse; otherwise they empty the till and the
// business stays shut for a while. Hitting them with bare hands or a bat is self-defence: the police mind only guns.
//
// Spawned automatically in the SantaRita level by UTransitSubsystem.
//
// Invented details: everything. The gang does not exist, the businesses are the invented ones of Player/PropertySystem and stand on
// streets, on nobody's door (docs/REALISM.md: no crimes in real businesses).
#pragma once

#include "City/WalkingBody.h"
#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "Racket.generated.h"

class APropertySystem;
class UCapsuleComponent;

USTRUCT()
struct FThug
{
	GENERATED_BODY()

	UPROPERTY()
	TObjectPtr<UCapsuleComponent> Capsule = nullptr;

	UPROPERTY()
	FWalkingBody Body;

	FVector2D Post = FVector2D::ZeroVector; // where they wait
	float Strength = 100.f, Walked = 0.f, SincePunch = 9.f;
	bool bDown = false;
};

UCLASS()
class ARacket : public AActor
{
	GENERATED_BODY()

public:
	ARacket();

	virtual void Tick(float DeltaSeconds) override;

	// they come to a business of the player; false: it is not the player's, or they are somewhere else already
	UFUNCTION(BlueprintCallable, Category = "Neon Torino|Racket")
	bool Come(int32 Business);
	// B: pays what they ask. False: they are not here
	UFUNCTION(BlueprintCallable, Category = "Neon Torino|Racket")
	bool Pay();
	// one of them is hit; false: it is not one of them, or down already
	bool Strike(const UPrimitiveComponent* Which, const FVector& Push, float Damage);

	// for the HUD and the tests
	UFUNCTION(BlueprintCallable, Category = "Neon Torino|Racket")
	FString GetWords(bool bItalian) const;
	UFUNCTION(BlueprintCallable, Category = "Neon Torino|Racket")
	int32 CountThugs(FVector& Nearest) const; // on their feet
	bool IsOn() const { return Target != INDEX_NONE; }
	FVector2D GetPlace() const { return Place; }

	UPROPERTY(EditAnywhere, Category = "Neon Torino|Racket")
	float Every = 480.f; // seconds of play between one visit and the next, more or less

	UPROPERTY(EditAnywhere, Category = "Neon Torino|Racket")
	float Patience = 180.f; // seconds until they help themselves

protected:
	virtual void BeginPlay() override;

private:
	static constexpr int32 NumThugs = 3;

	UPROPERTY(VisibleAnywhere)
	TObjectPtr<USceneComponent> Root;

	UPROPERTY()
	TArray<FThug> Thugs;

	UPROPERTY()
	TObjectPtr<APropertySystem> Properties;

	enum class EEnd : uint8 { None, Won, Paid, Lost } Ended = EEnd::None;
	int32 Target = INDEX_NONE, Last = INDEX_NONE, Prize = 0;
	FVector2D Place = FVector2D::ZeroVector;
	float Wait = 0.f, Left = 0.f, SayTime = 0.f, Near = 0.f;
	bool bNear = false, bAngry = false;

	int32 Tribute() const;
	void End(EEnd How);
	void Show(bool bOn);

	UFUNCTION()
	void OnThugHit(UPrimitiveComponent* HitComponent, AActor* OtherActor, UPrimitiveComponent* OtherComp, FVector NormalImpulse, const FHitResult& Hit);
};
