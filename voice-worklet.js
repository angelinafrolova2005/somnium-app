class SomniumPCM extends AudioWorkletProcessor {
 process(inputs){const a=inputs[0]?.[0];if(a?.length){const pcm=new Float32Array(a);this.port.postMessage(pcm,[pcm.buffer]);}return true;}
}
registerProcessor('somnium-pcm',SomniumPCM);
