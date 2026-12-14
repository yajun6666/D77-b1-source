#version 450
layout(location = 0) out vec4 color;
void main() {
    ivec2 p = ivec2(gl_FragCoord.xy);
    bool bright = ((p.x / 32 + p.y / 16) & 1) != 0;
    color = bright ? vec4(100000.0, 100000.0, 100000.0, 1.0)
                   : vec4(1.0, 0.5, 0.25, 1.0);
}
