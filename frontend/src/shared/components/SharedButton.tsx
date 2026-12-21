import * as React from "react";

import { Button, type ButtonProps } from "@/shared/components/ui/button";

/** Single application-wide button entry point (frontend skill §6.1).
 *  Features must use this — never restyle buttons per feature. */
export const SharedButton = React.forwardRef<
  HTMLButtonElement,
  ButtonProps
>(function SharedButton(props, ref) {
  return <Button ref={ref} {...props} />;
});
