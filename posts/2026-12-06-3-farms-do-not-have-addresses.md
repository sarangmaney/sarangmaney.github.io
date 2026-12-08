---
title: Farms do not have addresses
date: 2026-12-06
summary: Tatya App was supposed to send drones to farms. It failed at a question cities solved long ago, "where exactly is this place?", and that question became Taran-OS.
tags: Taran-OS, Tatya App, thinking
archive: Research diary
projects: Taran
---
When I put drone sales on hold, I still had drones in villages and operators who needed work. Tatya App was meant to fix that: a farmer asks for spraying, a nearby drone gets the order.

On paper it is a food-delivery app for farms. In practice it broke on the first step.

### The problem cities never have

A delivery app works because a city is already mapped. Every building has an address. Every road has a name. GPS takes you to the door.

A farm has none of that. There is no fixed route to the plot. The boundary is known to the family and maybe the talathi, not to any map. Two neighbouring plots can look identical from the road. A drone operator who arrives at "the field behind the temple" can lose an hour, or spray the wrong crop.

![A wide ploughed black-soil field near Latur](/img/latur-field.jpg "One field near Latur. Now try giving a stranger directions to its north-east corner.")

### What that taught me

The missing piece was not a better app. It was the layer under the app: a system that knows **where each farm is**, what is growing on it, and what it needs, so that equipment and services can find it.

That is why I started building **Taran-OS**. It gathers farm data and location into one place, so the next service, whether a drone, a soil test or an insurance check, does not start from zero.

### The principle

I keep coming back to one idea:

> Rural India does not need copies of city apps. It needs the infrastructure that city apps quietly depend on.

If that is true, then the most useful thing I can build is not the next app. It is the map, the data and the plumbing that many apps can stand on. I would like to hear from anyone who thinks I am wrong about this.
