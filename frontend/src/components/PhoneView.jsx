import { useEffect, useRef, useState } from "react";
import { Icon } from "./ui";

export default function PhoneView({ onClose }) {
  const dialog = useRef(null);
  const [url] = useState(() => {
    const current = new URL(window.location.href);
    current.searchParams.set("phone-preview", "1");
    return current.href;
  });
  useEffect(() => {
    const element = dialog.current;
    element.showModal();
    return () => element.close();
  }, []);
  return <dialog ref={dialog} className="phone-preview" aria-labelledby="phone-preview-title"
    onCancel={event=>{event.preventDefault();onClose();}}>
    <header><h2 id="phone-preview-title"><Icon name="phone" size={17}/>Phone view</h2>
      <button onClick={onClose} aria-label="Close phone view"><Icon name="close" size={17}/>Close</button></header>
    <iframe title="SalesGenie mobile workspace" src={url}/>
  </dialog>;
}

