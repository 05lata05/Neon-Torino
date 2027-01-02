// FindSystem<T>(World): the one actor of class T that runs a part of the city (traffic, people, weather, shops …), nullptr
// when there is none yet. Use it instead of looking through the actors of the level: the answer is remembered.
// For actors of which there are many (trams, cars) use TActorIterator.
// A new system: a line in UTransitSubsystem::OnWorldBeginPlay, and a row in the table of unreal/README.md.
#pragma once

#include "CoreMinimal.h"
#include "Engine/World.h"
#include "Transit/TransitSubsystem.h"

template <class T>
T* FindSystem(const UWorld* World)
{
	UTransitSubsystem* const Systems = World ? World->GetSubsystem<UTransitSubsystem>() : nullptr;
	return Systems ? Cast<T>(Systems->Find(T::StaticClass())) : nullptr;
}
