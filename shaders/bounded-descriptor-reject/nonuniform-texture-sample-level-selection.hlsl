float4 main(float2 uv : TEXCOORD0, nointerpolation uint descriptor_index : TEXCOORD1) : SV_Target
{
    Texture2D<float4> texture = ResourceDescriptorHeap[NonUniformResourceIndex(descriptor_index)];
    SamplerState sampler = SamplerDescriptorHeap[0];
    float4 color = texture.SampleLevel(sampler, uv, 0.0);

    [branch]
    if (uv.x > 0.5)
        color *= 2.0;
    else
        color *= 0.5;

    return color;
}
