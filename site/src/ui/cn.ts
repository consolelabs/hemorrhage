import { type ClassValue, clsx } from "clsx"
import { twMerge } from "tailwind-merge"

export const cn = (...all: ClassValue[]) => twMerge(clsx(all))
