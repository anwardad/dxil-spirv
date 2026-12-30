float4 main(float4 position : SV_Position, nointerpolation uint texture_index : TEXCOORD0, nointerpolation uint sampler_index : TEXCOORD1) : SV_Target0
{
    Texture2D<float4> texture = ResourceDescriptorHeap[NonUniformResourceIndex(texture_index)];
    SamplerState sampler = SamplerDescriptorHeap[NonUniformResourceIndex(sampler_index)];
    return texture.SampleGrad(sampler, position.xy, float2(0.01, 0.0), float2(0.0, 0.01));
}
